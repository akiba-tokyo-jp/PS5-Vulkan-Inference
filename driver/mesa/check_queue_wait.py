#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual actual-function wait/deadline tests with deterministic CPU-only clocks."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from build_checks import require

PREFIX=r'''/* Extracted winsys function: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"queue fixture failure: %s at %d\n",#x,__LINE__);exit(1); } } while(0)
#define MIN2(a,b) ((a)<(b)?(a):(b))
struct radv_ps5_queue { int unused; };
static uint64_t now,last_clock,step,deadline;
static unsigned polls,sleeps,max_sleep,mode,reset_seen;
static bool progressed;
static bool queue_fault;
enum radv_ps5_fault_reason { RADV_PS5_FAULT_WAIT=1 };
#if HAS_QUEUE_FAULT_HANDLING
static inline bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) { (void)q;return queue_fault; }
static inline void radv_ps5_queue_fail(struct radv_ps5_queue *q,enum radv_ps5_fault_reason r) { (void)q;(void)r;queue_fault=true; }
#endif
static uint64_t os_time_get_nano(void) { last_clock=now;now+=step;return last_clock; }
static uint64_t radv_ps5_queue_poll(struct radv_ps5_queue *q) {
 (void)q;polls++;
 if(mode==1) return 9;
 if(mode==2 && now>=1700000) return 9;
 if(mode==3 && now>=3000000) return 9;
 if(mode==3 && now>=2000000) { progressed=true;return 1; }
 return 0;
}
static void radv_ps5_sleep_us(unsigned us) {
 CHECK(us>0 && us<=1000);CHECK((uint64_t)us*1000<=deadline-last_clock);
 if(progressed && !reset_seen) { CHECK(us==50);reset_seen=1; }
 sleeps++;if(us>max_sleep)max_sleep=us;now+=(uint64_t)us*1000;
}
static void reset(unsigned scenario,uint64_t timeout) {
 now=last_clock=0;step=1000;deadline=timeout;mode=scenario;
 polls=sleeps=max_sleep=reset_seen=0;progressed=false;queue_fault=false;(void)queue_fault;
}
'''
MAIN=r'''
int main(void) {
 struct radv_ps5_queue q;
 reset(1,0);CHECK(radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(polls==1&&!sleeps);
 reset(0,0);CHECK(!radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(!sleeps);
 reset(0,1000);CHECK(!radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(!sleeps);
 reset(0,10000000);CHECK(!radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(sleeps>1&&max_sleep==1000);
 reset(2,10000000);CHECK(radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(sleeps>0&&now<deadline);
 reset(3,10000000);CHECK(radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(reset_seen&&now<deadline);
 reset(0,UINT64_MAX);CHECK(!radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(now>RADV_PS5_STALL_NS);
 reset(0,UINT64_MAX-1000);now=UINT64_MAX-10000;step=500;
 CHECK(!radv_ps5_queue_wait_seq(&q,9,deadline));CHECK(!sleeps&&now>=deadline);
 puts("{\"actual_queue_wait_cases\":8,\"requested_sleep_bounded\":true,\"progress_resets_backoff\":true,\"GPU_calls\":0}");
 return 0;
}
'''


def main(args):
    text=args.patched_source.read_text()
    start=text.index('bool\nradv_ps5_queue_wait_seq(')
    begin=text.index('{',start)
    at,depth=begin+1,1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    constants='\n'.join(re.findall(r'^#define RADV_PS5_(?:STALL|SPIN)_NS .+$',text,re.M))
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    source=out/'wait.c'
    guard='#define HAS_QUEUE_FAULT_HANDLING '+str(int('radv_ps5_queue_is_lost(' in text))+'\n'
    source.write_text(guard+PREFIX+constants+'\n'+text[start:at]+MAIN)
    compiled=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(source),
                             '-o',str(out/'wait.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compiled.stdout+compiled.stderr)
    require(compiled.returncode==0,compiled.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'wait.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['patched-source','clang','out']:
        p.add_argument('--'+name,type=Path,required=True)
    main(p.parse_args())
