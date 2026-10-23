#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual actual-function CPU sync fixtures and real host monotonic condition checks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from build_checks import require
from build_idle_marker import windows_argv

PREFIX=r'''/* Extracted functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"check failed: %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while(0)
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define VK_SUCCESS 0
#define VK_TIMEOUT 1
#define VK_ERROR_DEVICE_LOST (-4)
enum { thrd_success, thrd_timedout, thrd_error };
typedef int VkResult;
enum vk_sync_wait_flags { VK_SYNC_WAIT_ANY=1, VK_SYNC_WAIT_PENDING=2 };
struct vk_device { int unused; };
struct vk_sync { int unused; };
struct radv_ps5_sync { struct vk_sync base; bool pending; uint64_t seq; };
struct vk_sync_wait { struct vk_sync *sync; };
struct radv_ps5_queue { int sync_lock,sync_cond; };
static struct radv_ps5_queue queue;
static struct radv_ps5_sync states[16];
static uint64_t completed,now_ns,condition_deadline;
static unsigned polls,sleeps,condition_waits,locks;
static int condition_mode;
static bool queue_fault;
enum radv_ps5_fault_reason { RADV_PS5_FAULT_HOST_SYNC=1 };
#if HAS_QUEUE_FAULT_HANDLING
static inline bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) { (void)q;return queue_fault; }
static inline void radv_ps5_queue_fail(struct radv_ps5_queue *q,enum radv_ps5_fault_reason r) { (void)q;(void)r;queue_fault=true; }
#endif
static struct radv_ps5_queue *radv_ps5_sync_queue(void) { return &queue; }
static struct radv_ps5_sync *radv_ps5_sync(struct vk_sync *s) { return (struct radv_ps5_sync *)s; }
static uint64_t radv_ps5_queue_poll(struct radv_ps5_queue *q) { (void)q; polls++; return completed; }
static uint64_t os_time_get_nano(void) { return now_ns; }
static void mtx_lock(int *p) { (void)p; CHECK(locks==0); locks++; }
static void mtx_unlock(int *p) { (void)p; CHECK(locks==1); locks--; }
static void radv_ps5_sleep_us(unsigned us) { sleeps++; now_ns+=(uint64_t)us*1000; completed=10; }
static bool radv_ps5_queue_wait_seq(struct radv_ps5_queue *q,uint64_t seq,uint64_t deadline) {
 (void)q;(void)deadline;completed=seq;return true;
}
static int u_cnd_monotonic_timedwait(int *c,int *m,const struct timespec *t) {
 (void)c;(void)m;condition_waits++;
 condition_deadline=(uint64_t)t->tv_sec*1000000000+(uint64_t)t->tv_nsec;
 if(condition_mode==1) { now_ns=condition_deadline;return thrd_timedout; }
 if(condition_mode==2) return thrd_error;
 states[0].pending=true;states[0].seq=0;return thrd_success;
}
static void reset(void) {
 completed=0;now_ns=UINT64_C(1000000000);condition_deadline=0;
 polls=sleeps=condition_waits=locks=0;condition_mode=0;queue_fault=false;(void)queue_fault;
 for(unsigned i=0;i<16;i++) states[i]=(struct radv_ps5_sync){0};
}
'''
MAIN=r'''
int main(void) {
 struct vk_sync_wait waits[16];
 for(unsigned i=0;i<16;i++) waits[i].sync=&states[i].base;
 reset();CHECK(radv_ps5_sync_wait_many(0,0,waits,0,now_ns)==VK_SUCCESS);CHECK(!locks);
 reset();CHECK(radv_ps5_sync_wait_many(0,0,waits,VK_SYNC_WAIT_ANY,now_ns)==VK_SUCCESS);CHECK(!locks);
 reset();states[0].pending=true;CHECK(radv_ps5_sync_wait_many(0,1,waits,0,now_ns)==VK_SUCCESS);CHECK(!polls&&!locks);
 reset();CHECK(radv_ps5_sync_wait_many(0,1,waits,0,now_ns)==VK_TIMEOUT);CHECK(!condition_waits&&!locks);
 reset();condition_mode=1;CHECK(radv_ps5_sync_wait_many(0,1,waits,0,now_ns+1000000)==VK_TIMEOUT);
 CHECK(condition_waits==1&&!locks);
 reset();CHECK(radv_ps5_sync_wait_many(0,1,waits,0,now_ns+10000000)==VK_SUCCESS);
 CHECK(condition_deadline==UINT64_C(1001000000)&&condition_waits==1&&!locks);
 reset();condition_mode=2;CHECK(radv_ps5_sync_wait_many(0,1,waits,0,now_ns+10000000)==VK_ERROR_DEVICE_LOST);CHECK(!locks);
 reset();for(unsigned i=0;i<16;i++) { states[i].pending=true;states[i].seq=10; }
 CHECK(radv_ps5_sync_wait_many(0,16,waits,VK_SYNC_WAIT_ANY,now_ns+10000000)==VK_SUCCESS);
 CHECK(polls==@BUSY_POLLS@&&sleeps==1&&!locks);unsigned busy_polls=polls;
 reset();for(unsigned i=0;i<16;i++) { states[i].pending=true;states[i].seq=10; }states[0].seq=0;
 CHECK(radv_ps5_sync_wait_many(0,16,waits,VK_SYNC_WAIT_ANY,now_ns+10000000)==VK_SUCCESS);
 CHECK(polls==@READY_POLLS@&&!sleeps&&!locks);unsigned ready_polls=polls;
 reset();states[0].pending=true;states[0].seq=10;
 CHECK(radv_ps5_sync_wait_many(0,1,waits,VK_SYNC_WAIT_PENDING,now_ns)==VK_SUCCESS);CHECK(!polls&&!locks);
 printf("{\"actual_function_cases\":10,\"busy_poll_calls\":%u,\"host_ready_poll_calls\":%u,\"GPU_calls\":0}\n",busy_polls,ready_polls);
 return 0;
}
'''
REAL=r'''
#include "util/cnd_monotonic.h"
#include "util/os_time.h"
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"host condition check failed at %d\n",__LINE__);exit(1); } } while(0)
static mtx_t lock;
static struct u_cnd_monotonic condition;
static bool ready;
static int worker(void *p) {
 (void)p;struct timespec delay={0,2000000};thrd_sleep(&delay,0);
 CHECK(mtx_lock(&lock)==thrd_success);ready=true;
 CHECK(u_cnd_monotonic_signal(&condition)==thrd_success);CHECK(mtx_unlock(&lock)==thrd_success);return 0;
}
int main(void) {
 CHECK(mtx_init(&lock,mtx_plain)==thrd_success);CHECK(u_cnd_monotonic_init(&condition)==thrd_success);
 CHECK(mtx_lock(&lock)==thrd_success);
 uint64_t start=os_time_get_nano(),deadline=start+20000000;
 struct timespec until={(time_t)(deadline/1000000000),(long)(deadline%1000000000)};
 CHECK(u_cnd_monotonic_timedwait(&condition,&lock,&until)==thrd_timedout);
 uint64_t elapsed=os_time_get_nano()-start;
 CHECK(elapsed>=5000000 && elapsed<UINT64_C(5000000000));
 CHECK(mtx_unlock(&lock)==thrd_success);
 CHECK(mtx_lock(&lock)==thrd_success);thrd_t thread;CHECK(thrd_create(&thread,worker,0)==thrd_success);
 deadline=os_time_get_nano()+1000000000;
 until=(struct timespec){(time_t)(deadline/1000000000),(long)(deadline%1000000000)};
 while(!ready) CHECK(u_cnd_monotonic_timedwait(&condition,&lock,&until)==thrd_success);
 CHECK(mtx_unlock(&lock)==thrd_success);int result;CHECK(thrd_join(thread,&result)==thrd_success&&result==0);
 u_cnd_monotonic_destroy(&condition);mtx_destroy(&lock);
 printf("{\"real_host_condition_cases\":2,\"timeout_elapsed_ns\":%llu,\"GPU_calls\":0}\n",(unsigned long long)elapsed);
 return 0;
}
'''


def extract(text,name):
    marker='static '+('bool' if name=='radv_ps5_sync_ready' else 'VkResult')+'\n'+name+'('
    start=text.index(marker)
    begin=text.index('{',start)
    depth=1
    at=begin+1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[start:at]+'\n'


def checked(command,directory,log):
    result=subprocess.run([str(x) for x in command],cwd=directory,capture_output=True)
    log.write_bytes(result.stdout+result.stderr)
    require(result.returncode==0,result.stderr.decode('utf-8','replace')[-3500:])
    return result.stdout


def main(args):
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    source=args.patched_source.read_text()
    batched='sampled_completion' in source
    guard='#define HAS_QUEUE_FAULT_HANDLING '+str(int('radv_ps5_queue_is_lost(' in source))+'\n'
    test=guard+PREFIX+extract(source,'radv_ps5_sync_ready')+extract(source,'radv_ps5_sync_wait_many')+MAIN
    test=test.replace('@BUSY_POLLS@','2' if batched else '32').replace('@READY_POLLS@','0' if batched else '15')
    (out/'stub.c').write_text(test)
    entries=json.loads((args.host_build/'compile_commands.json').read_text())
    entry,=[e for e in entries if e['file'].endswith('/cnd_monotonic.c')]
    original=windows_argv(entry['command'])
    for kind,code in [('stub',test),('real',REAL)]:
        path=out/(kind+'.c')
        path.write_text(code)
        command=list(original)
        for flag,value in [('-c',path),('-o',out/(kind+'.obj')),('-MF',out/(kind+'.d'))]:
            command[command.index(flag)+1]=str(value)
        checked(command,entry['directory'],out/(kind+'-compile.private.log'))
        link=[original[0],out/(kind+'.obj')]
        if kind=='real':
            link.append(args.host_build/'src/util/libmesa_util.a')
            link.append(args.host_build/'src/c11/impl/libmesa_util_c11.a')
            link[0]=str(Path(original[0]).with_name('clang++.exe'))
        link+=['-o',out/(kind+'.exe')]
        checked(link,args.host_build,out/(kind+'-link.private.log'))
    result={kind:json.loads(checked([out/(kind+'.exe')],out,out/(kind+'-run.private.log')))
            for kind in ['stub','real']}
    result.update(source_sha256=hashlib.sha256(args.patched_source.read_bytes()).hexdigest(),
                  console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['patched-source','host-build','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    main(parser.parse_args())
