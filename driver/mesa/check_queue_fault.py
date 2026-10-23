#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual shared fault/callback/retention checks using actual patched functions."""
import argparse
import json
from pathlib import Path
import subprocess

from build_checks import require

PREFIX=r'''/* Extracted functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"fault fixture failed: %s at %d\n",#x,__LINE__);exit(1); } } while(0)
#define RADV_PS5_MAX_IN_FLIGHT 4
#define RADV_PS5_RING_BYTES (16u*1024u*1024u)
#define RADEON_DOMAIN_VRAM 1
#define p_atomic_read(p) __atomic_load_n((p),__ATOMIC_SEQ_CST)
#define p_atomic_add(p,v) __atomic_fetch_add((p),(v),__ATOMIC_SEQ_CST)
#define p_atomic_set(p,v) __atomic_store_n((p),(v),__ATOMIC_SEQ_CST)
static int cmpxchg(int *p,int old,int value) {
 __atomic_compare_exchange_n(p,&old,value,false,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return old;
}
#define p_atomic_cmpxchg(p,o,v) cmpxchg((p),(o),(v))
struct radv_ps5_memory { void *cpu;uint64_t bytes;int64_t physical;bool cleanup_failed; };
struct radv_ps5_in_flight { uint64_t seq;struct radv_ps5_memory dedicated; };
struct radv_ps5_queue {
 int fault_reason,sync_cond;uint64_t accepted_seq;
 unsigned in_flight_first,in_flight_count;
 struct radv_ps5_in_flight in_flight[RADV_PS5_MAX_IN_FLIGHT];
 struct radv_ps5_memory reusable_submission;
};
static unsigned notifications,physical_frees,wrapper_frees,unmaps,sparse_releases;
static uint64_t completed;
static int u_cnd_monotonic_broadcast(int *c) { (void)c;__atomic_fetch_add(&notifications,1,__ATOMIC_SEQ_CST);return 0; }
static uint64_t radv_ps5_queue_poll(struct radv_ps5_queue *q) { (void)q;return completed; }
static void radv_ps5_memory_free(struct radv_ps5_memory *m) { if(m->cpu){physical_frees++;m->cpu=0;} }
struct radeon_winsys { int unused; };
struct radv_ps5_winsys { struct radeon_winsys base;struct radv_ps5_queue *queue;uint64_t allocated_vram,allocated_gtt; };
struct radeon_winsys_bo { unsigned initial_domain; };
struct radv_ps5_bo { struct radeon_winsys_bo base;struct radv_ps5_memory memory;bool sparse,imported;void *placed; };
static uint64_t radv_ps5_allocated_bytes;
static struct radv_ps5_winsys *radv_ps5_winsys(struct radeon_winsys *w) { return (struct radv_ps5_winsys *)w; }
static struct radv_ps5_bo *radv_ps5_bo(struct radeon_winsys_bo *b) { return (struct radv_ps5_bo *)b; }
static void radv_ps5_vrange_release(struct radv_ps5_memory *m) { (void)m;sparse_releases++; }
static void radv_ps5_memory_unmap_at(void *p,uint64_t bytes,bool reserve) { (void)p;(void)bytes;(void)reserve;unmaps++; }
#if HAS_CHECKED_MEMORY
/* M02 cleanup outcomes are tested by check_memory_cleanup.py. These success
 * adapters keep this fixture focused on concurrent fault/retention behavior. */
static bool radv_ps5_memory_free_checked(struct radv_ps5_memory *m) { radv_ps5_memory_free(m);return true; }
static bool radv_ps5_vrange_release_checked(struct radv_ps5_memory *m) { radv_ps5_vrange_release(m);return true; }
static bool radv_ps5_memory_unmap_at_checked(void *p,uint64_t bytes,bool reserve) { radv_ps5_memory_unmap_at(p,bytes,reserve);return true; }
#endif
static void fixture_free(void *p) { CHECK(p);wrapper_frees++; }
#define free fixture_free
static int32_t radv_ps5_kick_error;
'''
MAIN=r'''
static DWORD WINAPI fail_thread(void *data) {
 struct radv_ps5_queue *q=data;
 for(unsigned i=0;i<10000;i++) radv_ps5_queue_fail(q,RADV_PS5_FAULT_SUBMIT);
 return 0;
}
int main(void) {
 struct radv_ps5_queue q={0};HANDLE threads[8];notifications=0;
 for(unsigned i=0;i<8;i++) { threads[i]=CreateThread(0,0,fail_thread,&q,0,0);CHECK(threads[i]); }
 for(unsigned i=0;i<8;i++) { CHECK(WaitForSingleObject(threads[i],10000)==WAIT_OBJECT_0);CloseHandle(threads[i]); }
 CHECK(radv_ps5_queue_is_lost(&q)&&notifications==1);
 radv_ps5_queue_fail(&q,RADV_PS5_FAULT_WAIT);CHECK(q.fault_reason==RADV_PS5_FAULT_SUBMIT&&notifications==1);
 q=(struct radv_ps5_queue){0};notifications=0;radv_ps5_kick_error=0;
 radv_ps5_platform_set_error_callback(radv_ps5_platform_failure,&q);
 radv_ps5_kick_fail(7);radv_ps5_kick_fail(9);
 CHECK(q.fault_reason==RADV_PS5_FAULT_PLATFORM&&radv_ps5_kick_error==7&&notifications==1);
 q=(struct radv_ps5_queue){0};completed=1;
 q.in_flight_count=2;q.in_flight[0].seq=1;q.in_flight[1].seq=2;
 q.in_flight[0].dedicated.cpu=(void *)1;q.in_flight[1].dedicated.cpu=(void *)2;
 /* Keep this case on the release path after Q06 adds bounded small-buffer
  * reuse. The separate storage fixture exercises eligible reuse exactly. */
 q.in_flight[0].dedicated.bytes=RADV_PS5_RING_BYTES+1u;
 physical_frees=0;radv_ps5_queue_retire(&q);CHECK(q.in_flight_count==1&&physical_frees==1);
 radv_ps5_queue_fail(&q,RADV_PS5_FAULT_SUBMIT);completed=2;
 radv_ps5_queue_retire(&q);CHECK(q.in_flight_count==1&&physical_frees==1);
 unsigned retained_cases=0;
 for(unsigned kind=0;kind<4;kind++) {
  struct radv_ps5_winsys ws={.queue=&q,.allocated_vram=64};
  struct radv_ps5_bo bo={.base={RADEON_DOMAIN_VRAM},.memory={.cpu=(void *)1,.bytes=64},
      .sparse=kind==1,.imported=kind==2,.placed=kind==3?(void *)2:0};
  physical_frees=wrapper_frees=unmaps=sparse_releases=0;radv_ps5_allocated_bytes=64;
  radv_ps5_buffer_destroy(&ws.base,&bo.base);
  CHECK(!physical_frees&&!wrapper_frees&&!unmaps&&!sparse_releases);
  CHECK(ws.allocated_vram==64&&radv_ps5_allocated_bytes==64);retained_cases++;
 }
 q=(struct radv_ps5_queue){0};
 for(unsigned kind=0;kind<4;kind++) {
  struct radv_ps5_winsys ws={.queue=&q,.allocated_vram=64};
  struct radv_ps5_bo bo={.base={RADEON_DOMAIN_VRAM},.memory={.cpu=(void *)1,.bytes=64},
      .sparse=kind==1,.imported=kind==2,.placed=kind==3?(void *)2:0};
  physical_frees=wrapper_frees=unmaps=sparse_releases=0;radv_ps5_allocated_bytes=64;
  radv_ps5_buffer_destroy(&ws.base,&bo.base);CHECK(wrapper_frees==1);
  if(kind==1) CHECK(sparse_releases==1&&!physical_frees);
  else if(kind==2) CHECK(!sparse_releases&&!physical_frees&&radv_ps5_allocated_bytes==64);
  else CHECK(physical_frees==1&&radv_ps5_allocated_bytes==0&&ws.allocated_vram==0);
 }
 printf("{\"concurrent_fault_calls\":80000,\"notifications_for_first_fault\":1,\"retained_BO_classes\":%u,\"normal_BO_classes\":4,\"ring_and_callback_cases\":2,\"GPU_calls\":0}\n",retained_cases);
 return 0;
}
'''


def function(text,name):
    name_at=text.index('\n'+name+'(')
    start=text.rfind('\n\n',0,name_at)+2
    begin=text.index('{',name_at)
    at,depth=begin+1,1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[start:at]+'\n'


def main(args):
    base=args.source/'src/amd/vulkan/winsys/ps5'
    header=(base/'radv_ps5_winsys.h').read_text()
    platform=(base/'radv_ps5_platform.c').read_text()
    winsys=(base/'radv_ps5_winsys.c').read_text()
    cs=(base/'radv_ps5_cs.c').read_text()
    bo=(base/'radv_ps5_bo.c').read_text()
    enum_start=header.index('enum radv_ps5_fault_reason {')
    enum_end=header.index('};',enum_start)+2
    callback_start=platform.index('static void (*radv_ps5_platform_error_callback)')
    callback_end=platform.index('\nvoid\nradv_ps5_platform_set_error_callback(',callback_start)
    callback=platform[callback_start:callback_end]+'\n'+function(platform,'radv_ps5_platform_set_error_callback')
    guard='#define HAS_CHECKED_MEMORY '+str(int('radv_ps5_memory_free_checked(' in bo))+'\n'
    code=guard+PREFIX+header[enum_start:enum_end]+'\n'+function(header,'radv_ps5_queue_is_lost')+function(header,'radv_ps5_queue_fail')
    code+=callback+function(platform,'radv_ps5_kick_fail')
    code+=function(winsys,'radv_ps5_platform_failure')+function(cs,'radv_ps5_queue_retire')+function(bo,'radv_ps5_buffer_destroy')+MAIN
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'fault.c').write_text(code)
    compile=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(out/'fault.c'),
                             '-o',str(out/'fault.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'fault.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','clang','out']:
        p.add_argument('--'+name,type=Path,required=True)
    main(p.parse_args())
