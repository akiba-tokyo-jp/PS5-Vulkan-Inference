#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check actual queue claim/retirement on a CPU with native ownership stubs."""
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
#include <string.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"queue storage: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
#define RADV_PS5_RING_WORDS 1024u
#define RADV_PS5_RING_BYTES UINT64_C(4096)
#define RADV_PS5_MAX_IN_FLIGHT 8
#define RADV_PS5_LARGE_BYTES 16
#define OS_TIMEOUT_INFINITE UINT64_MAX
#define RADV_PS5_FAULT_PLATFORM 1
#define align(v,a) (((v)+(a)-1)&~((a)-1))
struct radv_ps5_memory {uint8_t *cpu;uint64_t bytes;int64_t physical;bool cleanup_failed;};
struct radv_ps5_in_flight {uint64_t seq;uint32_t start,end;struct radv_ps5_memory dedicated;};
struct radv_ps5_queue {struct radv_ps5_memory ring;uint32_t ring_head;struct radv_ps5_in_flight in_flight[8];
 uint32_t in_flight_first,in_flight_count;struct radv_ps5_memory reusable_submission;bool fault;};
static uint64_t completed;static unsigned allocations,live,waits;static bool fail_free,fail_alloc,fail_wait;
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q){return q->fault;}
static void radv_ps5_queue_fail(struct radv_ps5_queue *q,int reason){CHECK(reason==1);q->fault=true;}
static uint64_t radv_ps5_queue_poll(struct radv_ps5_queue *q){(void)q;return completed;}
static bool radv_ps5_queue_wait_seq(struct radv_ps5_queue *q,uint64_t seq,uint64_t timeout){CHECK(timeout==UINT64_MAX);waits++;if(fail_wait)return false;CHECK(!q->fault);if(completed<seq)completed=seq;return true;}
static bool radv_ps5_memory_alloc(uint64_t bytes,uint64_t alignment,bool window,struct radv_ps5_memory *m){
 CHECK(alignment==16&&window);if(fail_alloc)return false;*m=(struct radv_ps5_memory){malloc(bytes),bytes,++allocations,false};CHECK(m->cpu);live++;return true;}
static bool radv_ps5_memory_free_checked(struct radv_ps5_memory *m){
 if(m->cleanup_failed)return false;if(fail_free){m->cleanup_failed=true;return false;}
 if(m->cpu){CHECK(live);free(m->cpu);live--;}*m=(struct radv_ps5_memory){.physical=-1};return true;}
'''
MAIN=r'''
static uint32_t random_state=0x51abc06;
static uint32_t next(void){random_state=random_state*1664525+1013904223;return random_state;}
static void init(struct radv_ps5_queue *q,uint32_t *ring){memset(q,0,sizeof(*q));q->ring.cpu=(uint8_t*)ring;completed=0;waits=0;}
static void drain(struct radv_ps5_queue *q){completed=UINT64_MAX;radv_ps5_queue_retire(q);CHECK(!q->in_flight_count);CHECK(radv_ps5_memory_free_checked(&q->reusable_submission));CHECK(!live);}
int main(void){
 uint32_t ring[1024];struct radv_ps5_queue q;init(&q,ring);
 for(uint64_t seq=1;seq<=50000;seq++){
  uint32_t count=1+next()%750;uint32_t *p=radv_ps5_queue_claim(&q,count,seq);CHECK(p&&!q.fault);
  const struct radv_ps5_in_flight *last=&q.in_flight[(q.in_flight_first+q.in_flight_count-1)%8];CHECK(last->seq==seq);
  for(unsigned i=0;i+1<q.in_flight_count;i++){
   const struct radv_ps5_in_flight *r=&q.in_flight[(q.in_flight_first+i)%8];if(r->seq<=completed)continue;
   if(last->dedicated.cpu)CHECK(r->dedicated.cpu!=last->dedicated.cpu);
   else if(!r->dedicated.cpu)CHECK(r->end<=last->start||last->end<=r->start);
  }
  if((next()%5)==0)completed=seq;
 }
 drain(&q);init(&q,ring);
 CHECK(radv_ps5_queue_claim(&q,700,1));completed=1;radv_ps5_queue_retire(&q);unsigned before=allocations;
 for(uint64_t seq=2;seq<=10001;seq++){CHECK(radv_ps5_queue_claim(&q,700,seq));completed=seq;radv_ps5_queue_retire(&q);CHECK(q.reusable_submission.bytes==2800&&live==1);}
 CHECK(allocations==before);drain(&q);
 init(&q,ring);q.in_flight_count=3;
 for(unsigned i=0;i<3;i++)q.in_flight[i]=(struct radv_ps5_in_flight){i+1,i*100,(i+1)*100,{.physical=-1}};
 CHECK(radv_ps5_queue_claim(&q,400,4)==ring&&waits==1&&completed==3&&q.in_flight_count==1);drain(&q);
 init(&q,ring);fail_alloc=true;CHECK(!radv_ps5_queue_claim(&q,700,1)&&!q.in_flight_count&&!live);fail_alloc=false;
 init(&q,ring);q.in_flight_count=1;q.in_flight[0]=(struct radv_ps5_in_flight){1,0,512,{.physical=-1}};fail_wait=true;
 CHECK(!radv_ps5_queue_claim(&q,400,2)&&q.in_flight_count==1);fail_wait=false;drain(&q);
 init(&q,ring);CHECK(radv_ps5_queue_claim(&q,700,1));completed=1;radv_ps5_queue_retire(&q);
 CHECK(radv_ps5_queue_claim(&q,800,2));completed=2;fail_free=true;radv_ps5_queue_retire(&q);
 CHECK(q.fault&&q.in_flight_count==1&&q.reusable_submission.cleanup_failed&&live==2);
 before=allocations;CHECK(!radv_ps5_queue_claim(&q,4,3)&&allocations==before&&live==2);
 puts("{\"actual_ring_ownership_cases\":50000,\"warm_dedicated_reuse_cycles\":10000,\"warm_Direct_allocations\":0,\"overlap_wait_calls_before\":3,\"overlap_wait_calls_after\":1,\"fault_retained_allocations\":2,\"GPU_calls\":0}");
}
'''


def extract(text,name):
    match=re.search(r'static (?:void|uint32_t \*)\s*\n'+name+r'\(',text)
    require(match,'Missing actual queue function: '+name)
    at=text.index('{',match.start())+1
    depth=1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[match.start():at]+'\n'


def main(args):
    text=args.patched_source.read_text()
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'storage.c').write_text(PREFIX+extract(text,'radv_ps5_queue_retire')+extract(text,'radv_ps5_queue_claim')+MAIN)
    compile=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(out/'storage.c'),'-o',str(out/'storage.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'storage.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False,ring_model_words=1024,
                  production_ring_words=4194304,production_reuse_cap_bytes=16777216)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('patched-source','clang','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    main(parser.parse_args())
