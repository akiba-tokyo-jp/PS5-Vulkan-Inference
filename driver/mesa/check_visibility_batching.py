#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Instrument actual flush loop without executing CPU/GPU cache instructions."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from build_checks import require
from pc_fixture import ROOT, composed, function, run
from pc_visibility import check_model

PREFIX = r'''
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"visibility:%d %s\n",__LINE__,#x);exit(1);}}while(0)
static uintptr_t lines[128];static unsigned line_count,fences;
static void pc_fence(void) {fences++;}
static void pc_line(uintptr_t at) {CHECK(!(at%64) && line_count<128);lines[line_count++]=at;}
#define __builtin_ia32_mfence() pc_fence()
'''
MAIN = r'''
int main(void) {
 uint64_t cases=0;
 for(uintptr_t offset=0;offset<128;offset++)for(size_t size=0;size<=512;size++) {
  line_count=fences=0;uintptr_t address=0x1000+offset;radv_ps5_cpu_flush((void *)address,size);
  unsigned expected=size?(unsigned)(((address+size-1)/64)-(address/64)+1):0;
  CHECK(line_count==expected && fences==(size?2u:0));
  for(unsigned i=0;i<expected;i++)CHECK(lines[i]==(address/64+i)*64);
  cases++;
 }
 uint32_t random=702;uint64_t original_ops=0,candidate_ops=0;
 for(unsigned cohort=0;cohort<10000;cohort++) {
  struct pc_flush_span spans[8];bool expected[8]={0};
  line_count=fences=0;
  for(unsigned i=0;i<8;i++) {
   random=random*1664525u+1013904223u;uintptr_t start=0x1000+(random%400);
   random=random*1664525u+1013904223u;size_t bytes=1+(random%64);
   spans[i]=(struct pc_flush_span){start,bytes,1,1,cohort,true};
   radv_ps5_cpu_flush((void *)start,bytes);
  }
  original_ops+=line_count;unsigned original_fences=fences;
  for(unsigned i=0;i<line_count;i++)expected[(lines[i]-0x1000)/64]=true;
  line_count=fences=0;CHECK(pc_batch_flush(spans,8) && fences==original_fences);
  bool actual[8]={0};for(unsigned i=0;i<line_count;i++) {unsigned n=(lines[i]-0x1000)/64;CHECK(!actual[n]);actual[n]=true;}
  CHECK(!memcmp(expected,actual,sizeof(expected)));candidate_ops+=line_count;
 }
 struct pc_flush_span rejected[2]={{0x1000,64,1,1,1,true},{0x1000,64,1,2,1,true}};
 line_count=fences=0;CHECK(!pc_batch_flush(rejected,2) && !line_count && !fences);
 printf("{\"actual_flush_range_cases\":%"PRIu64",\"actual_source_candidate_cohorts\":10000,\"original_line_operations\":%"PRIu64",\"candidate_line_operations\":%"PRIu64",\"preserved_fences_per_cohort\":16,\"cache_instruction_calls_executed\":0,\"fences_instrumented\":true}\n",cases,original_ops,candidate_ops);return 0;
}
'''


def main(args):
    model = check_model()
    child = subprocess.run([sys.executable, '-B', '-O', str(Path(__file__).resolve()), '--model-only'],
                           capture_output=True, text=True, timeout=60)
    require(child.returncode == 0 and json.loads(child.stdout) == model, child.stderr or 'Model differs under -O')
    rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_platform.c'
    source, notice = composed(args.composed_source, rel)
    body = function(source, 'radv_ps5_cpu_flush')
    operation = '__asm__ volatile("clflushopt %0" : "+m"(*(volatile char *)at));'
    require(body.count(operation) == 1 and body.count('__builtin_ia32_mfence();') == 2,
            'Unrecognized cache operation control flow')
    body = body.replace(operation, 'pc_line(at);')
    candidate = ROOT / 'driver/mesa/fixtures/pc_flush_batch_candidate.c'
    run(args, 't02-visibility', notice + '\n#include <string.h>\n' + PREFIX + body + candidate.read_text() + MAIN,
        {'platform': args.composed_source / rel, 'model': ROOT / 'driver/mesa/pc_visibility.py', 'candidate': candidate},
        {'proof_model_normal_and_optimized': model,
         'instrumentation': 'Only CLFLUSHOPT and MFENCE operations replaced by recorders; actual range loop unchanged',
         'batching_candidate': 'Frozen same-generation private command publication; all original fences retained',
         'admission': 'No production callsite supplies multiple frozen same-publication requests; no runtime patch'})


if __name__ == '__main__':
    if sys.argv[1:] == ['--model-only']:
        print(json.dumps(check_model()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ['composed-source', 'clang', 'out']:
            parser.add_argument('--' + name, type=Path, required=True)
        main(parser.parse_args())
