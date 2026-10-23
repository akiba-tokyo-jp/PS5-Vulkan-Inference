#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual actual-function platform initialization failures with CPU-only stubs."""
import argparse
import json
from pathlib import Path
import subprocess

from build_checks import require

PREFIX=r'''/* Extracted functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"platform fixture failed: %s at %d\n",#x,__LINE__);exit(1); } } while(0)
enum { thrd_success=0,thrd_error=1,mtx_plain=0 };
typedef int mtx_t;
typedef int cnd_t;
typedef int thrd_t;
typedef int once_flag;
#define ONCE_FLAG_INIT 0
#define p_atomic_read(p) (*(p))
#define p_atomic_set(p,v) (*(p)=(v))
#define p_atomic_add(p,v) (*(p)+=(v))
#if HAS_PLATFORM_FAULT_CALLBACK
static int fixture_cmpxchg(int *p,int old,int value) { int before=*p;if(before==old)*p=value;return before; }
#endif
#define p_atomic_cmpxchg(p,o,v) fixture_cmpxchg((p),(o),(v))
static unsigned init_calls,destroy_calls,agc_calls,flush_calls,signal_calls,suspend_calls;
static unsigned fail_mtx,fail_cond,fail_thread,fail_signal,fail_lock;
static int agc_result,suspend_result;
static int (*worker_entry)(void *);
static int mtx_init(int *m,int type) { (void)type;init_calls++;if(init_calls==fail_mtx)return thrd_error;*m=1;return 0; }
static void mtx_destroy(int *m) { CHECK(*m==1);*m=0;destroy_calls++; }
#if UTIL_FUTEX_SUPPORTED
static void simple_mtx_init(int *m,int type) { (void)type;*m=1; }
#endif
static void simple_mtx_destroy(int *m) { mtx_destroy(m); }
static int mtx_lock(int *m) { CHECK(*m==1);if(fail_lock)return thrd_error;*m=2;return 0; }
static int mtx_unlock(int *m) { CHECK(*m==2);*m=1;return 0; }
static int cnd_init(int *c) { if(fail_cond)return thrd_error;*c=1;return 0; }
static int u_cnd_monotonic_init(int *c) { return cnd_init(c); }
static void cnd_destroy(int *c) { CHECK(*c==1);*c=0; }
static int cnd_wait(int *c,int *m) { CHECK(*c==1&&*m==2);return thrd_error; }
static int cnd_signal(int *c) { CHECK(*c==1);signal_calls++;return fail_signal?thrd_error:0; }
static int thrd_create(int *t,int (*entry)(void *),void *arg) {
 (void)arg;if(fail_thread)return thrd_error;*t=1;worker_entry=entry;return 0;
}
static void call_once(int *flag,void (*fn)(void)) { if(!*flag){*flag=1;fn();} }
static __attribute__((unused)) uint64_t os_time_get_nano(void) { static uint64_t time;return ++time; }
static void radv_ps5_cpu_flush(const void *p,size_t bytes) { (void)p;(void)bytes;flush_calls++; }
struct ps5_agc_submit_description { uint32_t *words;uint32_t word_count; };
static int sceAgcDriverSubmitDcb(struct ps5_agc_submit_description *d) {
 CHECK(d->words&&d->word_count);agc_calls++;return agc_result;
}
static int sceAgcSuspendPoint(void) { suspend_calls++;return suspend_result; }
struct radv_ps5_queue { int submit_lock,sync_lock,sync_cond; };
'''
MAIN=r'''
static void reset(void) {
 init_calls=destroy_calls=agc_calls=flush_calls=signal_calls=suspend_calls=0;
 fail_mtx=fail_cond=fail_thread=fail_signal=fail_lock=0;agc_result=suspend_result=0;
 worker_entry=0;radv_ps5_kick_once=0;radv_ps5_kick_error=-1;
 radv_ps5_kick_lock=radv_ps5_kick_wanted=radv_ps5_kick_thread=0;radv_ps5_kick_pending=false;
}
int main(void) {
 unsigned cases=0;struct radv_ps5_queue queue;uint32_t words[4]={0};
 for(unsigned index=1;index<=(UTIL_FUTEX_SUPPORTED?1:2);index++) {
  reset();queue=(struct radv_ps5_queue){0};fail_mtx=index;
  CHECK(!radv_ps5_queue_init_locks(&queue));cases++;
 }
 reset();queue=(struct radv_ps5_queue){0};fail_cond=1;
 CHECK(!radv_ps5_queue_init_locks(&queue));CHECK(destroy_calls==2);cases++;
 reset();queue=(struct radv_ps5_queue){0};CHECK(radv_ps5_queue_init_locks(&queue));cases++;
 for(unsigned index=0;index<3;index++) {
  reset();if(index==0)fail_mtx=1;if(index==1)fail_cond=1;if(index==2)fail_thread=1;
  CHECK(radv_ps5_submit(words,4,0,0)!=0);CHECK(!agc_calls&&!flush_calls);
  CHECK(radv_ps5_submit(words,4,0,0)!=0);CHECK(!agc_calls);cases++;
 }
 reset();CHECK(radv_ps5_submit(words,4,0,0)==0);CHECK(agc_calls==1&&signal_calls==1&&worker_entry);cases++;
 reset();agc_result=7;CHECK(radv_ps5_submit(words,4,0,0)==7);CHECK(agc_calls==1&&!signal_calls);cases++;
 reset();fail_signal=1;CHECK(radv_ps5_submit(words,4,0,0)!=0);CHECK(agc_calls==1);
 CHECK(radv_ps5_submit(words,4,0,0)!=0);CHECK(agc_calls==1);cases++;
 reset();CHECK(radv_ps5_submit(words,4,0,0)==0);suspend_result=11;
 CHECK(worker_entry(0)==11&&radv_ps5_kick_error==11&&suspend_calls==1);
 CHECK(radv_ps5_submit(words,4,0,0)==11&&agc_calls==1);cases++;
 reset();CHECK(radv_ps5_submit(words,4,0,0)==0);
 CHECK(worker_entry(0)!=0&&radv_ps5_kick_error!=0&&radv_ps5_kick_lock==1);cases++;
 reset();fail_lock=1;CHECK(radv_ps5_submit(words,4,0,0)!=0);CHECK(agc_calls==1);cases++;
 printf("{\"platform_init_cases\":%u,\"futex_path\":%d,\"GPU_calls\":0}\n",cases,UTIL_FUTEX_SUPPORTED);
 return 0;
}
'''


def extract_function(text,marker):
    start=text.index(marker)
    begin=text.index('{',start)
    at,depth=begin+1,1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[start:at]+'\n'


def main(args):
    platform=args.platform_source.read_text()
    winsys=args.winsys_source.read_text()
    start=platform.index('static uint64_t radv_ps5_submit_ns[3];')
    if 'RADV_PS5_PLATFORM_OBSERVER_NOW' in platform:
        # V01 places this declaration inside its observer conditional. Retain
        # the complete actual conditional instead of starting in its body.
        start=platform.rfind('#if defined(RADV_PS5_EXPERIMENT_TELEMETRY)',0,start)
        require(start>=0,'Missing complete platform observer conditional')
    end=platform.index('\nvoid\nradv_ps5_submit_times(',start)
    callback=''
    if 'static void (*radv_ps5_platform_error_callback)' in platform:
        left=platform.index('static void (*radv_ps5_platform_error_callback)')
        declaration_end=platform.index('\nvoid\nradv_ps5_platform_set_error_callback(',left)
        callback=platform[left:declaration_end]+'\n'+extract_function(platform,'void\nradv_ps5_platform_set_error_callback(')
    guard='#define HAS_PLATFORM_FAULT_CALLBACK '+str(int(bool(callback)))+'\n'
    code=guard+PREFIX+callback+extract_function(winsys,'static bool\nradv_ps5_queue_init_locks(')+platform[start:end]+MAIN
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'platform.c').write_text(code)
    results=[]
    for futex in [0,1]:
        for telemetry in [False,True]:
            tag=str(futex)+'-'+('observer' if telemetry else 'disabled')
            exe=out/('platform-'+tag+'.exe')
            command=[str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',
                '-DUTIL_FUTEX_SUPPORTED='+str(futex),str(out/'platform.c'),'-o',str(exe)]
            if telemetry:
                command.append('-DRADV_PS5_EXPERIMENT_TELEMETRY=1')
            compile=subprocess.run(command,capture_output=True)
            (out/('compile-'+tag+'.private.log')).write_bytes(compile.stdout+compile.stderr)
            require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
            run=subprocess.run([str(exe)],capture_output=True)
            (out/('run-'+tag+'.private.log')).write_bytes(run.stdout+run.stderr)
            require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
            record=json.loads(run.stdout)
            record['telemetry_enabled']=telemetry
            results.append(record)
    result=dict(cases=results,console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['platform-source','winsys-source','clang','out']:
        p.add_argument('--'+name,type=Path,required=True)
    main(p.parse_args())
