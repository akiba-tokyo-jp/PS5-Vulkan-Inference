#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise actual marker reconstruction and sequence admission on a CPU."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from build_checks import require

PREFIX=r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"sequence fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
#define RADV_PS5_FAULT_SUBMIT 1
struct radv_ps5_queue {uint64_t submitted_seq,completed_seq;volatile uint32_t *marker;bool fault;};
static struct radv_ps5_queue *active;static uint32_t marker;static int hook;
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q){return q->fault;}
static void radv_ps5_queue_fail(struct radv_ps5_queue *q,int reason){CHECK(reason==1);q->fault=true;}
static uint64_t p_atomic_read(uint64_t *value){return *value;}
static uint64_t p_atomic_cmpxchg(uint64_t *value,uint64_t old,uint64_t replacement){
 if(hook==2){hook=0;*value=active->submitted_seq;}
 uint64_t seen=*value;if(seen==old)*value=replacement;return seen;}
static void radv_ps5_cpu_flush(const void *p,size_t n){CHECK(p==(const void*)&marker&&n==4);if(hook==1){hook=0;active->submitted_seq++;marker=(uint32_t)active->submitted_seq;}}
'''
MAIN=r'''
static uint64_t random_state=UINT64_C(0x51abc12);
static uint64_t next(void){random_state=random_state*UINT64_C(6364136223846793005)+1;return random_state;}
int main(void){
 struct radv_ps5_queue q={.marker=&marker};active=&q;
 for(unsigned i=0;i<500000;i++){
  uint64_t submitted=((uint64_t)(i%4)<<32)+(uint32_t)next();
  uint64_t outstanding=next()%4096;if(outstanding>submitted)outstanding=submitted;
  uint64_t known=submitted-outstanding,done=known+next()%(outstanding+1);
  q.submitted_seq=submitted;q.completed_seq=known;marker=(uint32_t)done;hook=0;
  CHECK(radv_ps5_queue_poll(&q)==done&&q.completed_seq==done);
  uint64_t sequence=0;CHECK(radv_ps5_queue_next_sequence(&q,&sequence)&&sequence==submitted+1);
 }
 q=(struct radv_ps5_queue){.submitted_seq=1,.completed_seq=0,.marker=&marker};marker=UINT32_MAX;
 CHECK(radv_ps5_queue_poll(&q)==0&&q.completed_seq==0);
 q.submitted_seq=UINT64_C(1)<<32;q.completed_seq=q.submitted_seq-3;marker=0;
 CHECK(radv_ps5_queue_poll(&q)==q.submitted_seq);
 q.submitted_seq=20;q.completed_seq=10;marker=15;hook=1;
 CHECK(radv_ps5_queue_poll(&q)==10&&q.completed_seq==10&&q.submitted_seq==21);
 marker=15;hook=2;CHECK(radv_ps5_queue_poll(&q)==21&&q.completed_seq==21);
 q.submitted_seq=100;q.completed_seq=90;marker=80;hook=0;CHECK(radv_ps5_queue_poll(&q)==90);
 const uint64_t pairs[][2]={{UINT64_MAX,UINT64_MAX},{10,11},{UINT32_MAX,0},{UINT64_C(1)<<32,0}};
 for(unsigned i=0;i<4;i++){q.submitted_seq=pairs[i][0];q.completed_seq=pairs[i][1];q.fault=false;uint64_t sequence=7;
 CHECK(!radv_ps5_queue_next_sequence(&q,&sequence)&&q.fault&&sequence==7);}
 q.submitted_seq=100;q.completed_seq=99;q.fault=true;uint64_t sequence=7;
 CHECK(!radv_ps5_queue_next_sequence(&q,&sequence)&&sequence==7);
 puts("{\"actual_marker_reference_cases\":500000,\"actual_admission_reference_cases\":500000,\"wrap_race_stale_and_rejection_cases\":10,\"GPU_calls\":0}");
}
'''


def extract(text,name):
    match=re.search(r'(?:static inline bool|uint64_t)\n'+name+r'\(',text)
    require(match,'Missing actual sequence function: '+name)
    at=text.index('{',match.start())+1
    depth=1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[match.start():at]+'\n'


def main(args):
    source=args.patched_source
    text=(source/'radv_ps5_winsys.c').read_text()
    header=(source/'radv_ps5_winsys.h').read_text()
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'sequence.c').write_text(PREFIX+extract(text,'radv_ps5_queue_poll')+extract(header,'radv_ps5_queue_next_sequence')+MAIN)
    compile=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(out/'sequence.c'),'-o',str(out/'sequence.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'sequence.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('patched-source','clang','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    main(parser.parse_args())
