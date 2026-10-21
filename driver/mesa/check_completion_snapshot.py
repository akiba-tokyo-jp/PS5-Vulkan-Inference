#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual deterministic interleaving tests using the actual PS5 poll function.

No GPU access. The original must reproduce the bug; a fixed source must never
invent completion when the GPU marker advances after the submitted snapshot.
"""
import argparse
import json
from pathlib import Path
import subprocess

PREFIX = r'''
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
struct radv_ps5_queue {uint64_t submitted_seq,completed_seq;volatile uint32_t *marker;};
static struct radv_ps5_queue *active;
static uint64_t inject_delta;
#define p_atomic_read(p) (*(p))
static uint64_t p_atomic_cmpxchg(uint64_t*p,uint64_t old,uint64_t n){uint64_t v=*p;if(v==old)*p=n;return v;}
static void radv_ps5_cpu_flush(const void*p,size_t b){
 (void)p;(void)b;
 if(inject_delta){active->submitted_seq+=inject_delta;*active->marker=(uint32_t)active->submitted_seq;inject_delta=0;}
}
'''
SUFFIX = r'''
int main(void){
 const uint64_t starts[]={10,UINT64_C(0xfffffffe),UINT64_C(0xffffffff),UINT64_C(0x100000000),UINT64_C(0x1ffffffff),UINT64_C(0x1000000000)};
 const uint64_t deltas[]={1,2,7,4096}; unsigned cases=0,false_completions=0,deferred=0;
 for(unsigned a=0;a<sizeof(starts)/sizeof(starts[0]);a++)for(unsigned b=0;b<sizeof(deltas)/sizeof(deltas[0]);b++){
  volatile uint32_t marker=(uint32_t)(starts[a]-1);
  struct radv_ps5_queue q={starts[a],starts[a]-1,&marker};active=&q;inject_delta=deltas[b];
  uint64_t value=radv_ps5_queue_poll(&q);cases++;
  if(value>q.submitted_seq)false_completions++;
  if(value==starts[a]-1){deferred++;uint64_t next=radv_ps5_queue_poll(&q);
   if(next!=q.submitted_seq){puts("FAIL deferred poll did not progress");return 4;}}
 }
 printf("cases=%u false_completions=%u deferred_then_progress=%u\n",cases,false_completions,deferred);
 return @EXPECT_BUG@ ? (false_completions>0?0:3) : (false_completions==0&&deferred==cases?0:3);
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original-source', type=Path, required=True)
    p.add_argument('--fixed-source', type=Path, required=True)
    p.add_argument('--clang', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    assert not a.out.exists()
    a.out.mkdir(parents=True)
    results = {}
    for name, source, bug in [('original', a.original_source, 1), ('fixed', a.fixed_source, 0)]:
        text = source.read_text(encoding='utf-8')
        start = text.index('uint64_t\nradv_ps5_queue_poll(')
        end = text.index('\n/* A marker', start)
        generated = a.out/(name+'.c')
        generated.write_text(PREFIX+text[start:end]+SUFFIX.replace('@EXPECT_BUG@', str(bug)), encoding='utf-8')
        exe = (a.out/(name+'.exe')).resolve()
        subprocess.run([str(a.clang), '-std=c11', '-Wall', '-Wextra', '-Werror', str(generated), '-o', str(exe)], check=True)
        r = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
        results[name] = r.stdout.strip()
    (a.out/'result.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
