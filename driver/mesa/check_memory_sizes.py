#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually exercise actual checked helpers and command growth on a CPU."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require


def function(text, name):
    import re
    match = re.search(r'(?:static\s+)?(?:inline\s+)?(?:bool|void(?: \*)?|uint64_t|VkResult)\n' + name + r'\(', text)
    require(match is not None, 'Missing actual function: ' + name)
    begin = text.index('{', match.start())
    at, depth = begin + 1, 1
    while depth:
        depth += (text[at] == '{') - (text[at] == '}')
        at += 1
    return text[match.start():at] + '\n'


PREFIX = r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"size fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
#define RADV_PS5_GPU_ADDRESS_LIMIT (UINT64_C(1)<<47)
#define RADV_PS5_PAGE_BYTES UINT64_C(0x4000)
#define RADV_PS5_CS_MAX_CHUNK_DW (256u*1024)
#define VK_SUCCESS 0
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define MIN2(a,b) ((a)<(b)?(a):(b))
struct ac_cmdbuf {uint32_t cdw,max_dw,*buf;};
struct radv_ps5_cs_chunk {uint32_t *words,cdw,max_dw;bool starts_submission;};
struct radv_ps5_cs {struct ac_cmdbuf base;int status;uint32_t words_in_chunks;bool buf_starts_submission;struct radv_ps5_cs_chunk chunks;};
static unsigned allocations,grows;
static bool allocation_ok=true;
static struct radv_ps5_cs *radv_ps5_cs(struct ac_cmdbuf *base) {return (struct radv_ps5_cs *)base;}
static struct radv_ps5_cs_chunk *grow(struct radv_ps5_cs_chunk *chunk) {grows++;return chunk;}
#define util_dynarray_grow(p,type,count) grow(p)
#define util_dynarray_pop(p,type) (*(p))
static bool radv_ps5_cs_alloc(struct radv_ps5_cs *cs,uint32_t count) {allocations++;cs->base.max_dw=count;cs->base.cdw=0;return allocation_ok;}
static uint32_t radv_ps5_cs_words(const struct radv_ps5_cs *cs) {return cs->words_in_chunks+cs->base.cdw;}
'''

MAIN = r'''
int main(void) {
 uint64_t out=7;
 CHECK(radv_ps5_u64_add(UINT64_MAX-1,1,&out)&&out==UINT64_MAX);
 CHECK(!radv_ps5_u64_add(UINT64_MAX,1,&out)&&out==UINT64_MAX);
 CHECK(radv_ps5_align_checked(UINT64_MAX-4095,4096,UINT64_MAX,&out)&&out==UINT64_MAX-4095);
 CHECK(!radv_ps5_align_checked(UINT64_MAX-4094,4096,UINT64_MAX,&out));
 CHECK(!radv_ps5_align_checked(0,0,UINT64_MAX,&out));
 CHECK(!radv_ps5_align_checked(1,3,UINT64_MAX,&out));
 CHECK(radv_ps5_memory_request_valid(0,0,UINT64_C(1)<<32));
 CHECK(radv_ps5_memory_request_valid((UINT64_C(1)<<32)-1,3,UINT64_C(1)<<32));
 CHECK(!radv_ps5_memory_request_valid((UINT64_C(1)<<32)+1,0,UINT64_C(1)<<32));
 CHECK(!radv_ps5_memory_request_valid(1,RADV_PS5_GPU_ADDRESS_LIMIT+1,RADV_PS5_GPU_ADDRESS_LIMIT));
 CHECK(!radv_ps5_memory_request_valid(UINT64_MAX,1,RADV_PS5_GPU_ADDRESS_LIMIT));
 uint64_t seed=UINT64_C(0x51ab5f01);
 for(unsigned i=0;i<200000;i++) {
  seed=seed*UINT64_C(6364136223846793005)+1;
  uint64_t value=seed,alignment=UINT64_C(1)<<(i%63),limit=UINT64_MAX-(i%4097);
  bool expected=value<=UINT64_MAX-(alignment-1);
  uint64_t rounded=expected?((value+alignment-1)&~(alignment-1)):0;
  expected=expected&&rounded<=limit;
  CHECK(radv_ps5_align_checked(value,alignment,limit,&out)==expected);
  if(expected)CHECK(out==rounded&&out%alignment==0&&out>=value&&out-value<alignment);
 }
 struct radv_ps5_cs cs={.base={.cdw=32,.max_dw=64},.status=VK_SUCCESS,.words_in_chunks=64};
 radv_ps5_cs_grow(&cs.base,100);CHECK(cs.status==VK_SUCCESS&&cs.words_in_chunks==96&&cs.base.max_dw==128&&grows==1&&allocations==1);
 const uint64_t bad[][3]={{0,0,UINT64_MAX},{UINT32_MAX,0,0},{UINT32_MAX-15,0,0},{UINT32_MAX-16,0,1},{UINT32_MAX-20,0,5},{UINT32_MAX,1,0}};
 for(unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++) {
  cs=(struct radv_ps5_cs){.base={.cdw=(uint32_t)bad[i][1],.max_dw=64},.status=VK_SUCCESS,.words_in_chunks=(uint32_t)bad[i][0]};
  grows=allocations=0;radv_ps5_cs_grow(&cs.base,(size_t)bad[i][2]);
  CHECK(cs.status==VK_ERROR_OUT_OF_HOST_MEMORY&&!grows&&!allocations&&cs.words_in_chunks==bad[i][0]);
 }
 cs=(struct radv_ps5_cs){.base={.cdw=32,.max_dw=64},.status=-4};
 grows=allocations=0;radv_ps5_cs_grow(&cs.base,100);CHECK(!grows&&!allocations&&cs.base.cdw==0&&cs.status==-4);
 cs=(struct radv_ps5_cs){.base={.cdw=1,.max_dw=64},.status=VK_SUCCESS,.words_in_chunks=UINT32_MAX-33};
 grows=allocations=0;radv_ps5_cs_grow(&cs.base,16);CHECK(cs.status==VK_SUCCESS&&cs.base.max_dw==32&&cs.words_in_chunks==UINT32_MAX-32);
 struct radv_ps5_cs a={.words_in_chunks=UINT32_MAX-1,.base={.cdw=1}},b={.words_in_chunks=UINT32_MAX-2,.base={.cdw=2}};
 struct ac_cmdbuf *streams[]={&a.base,&b.base};
 CHECK(radv_ps5_count_streams(streams,2)==UINT64_C(2)*UINT32_MAX);
 puts("{\"actual_alignment_property_cases\":200000,\"boundary_cases\":21,\"growth_rejects_before_allocation\":true,\"stream_total_exceeds_uint32_without_wrap\":true}");
}
'''


def main(args):
    source = args.source / 'src/amd/vulkan/winsys/ps5'
    header = (source / 'radv_ps5_checked.h').read_text()
    cs = (source / 'radv_ps5_cs.c').read_text()
    extracted = ''.join(function(header, n) for n in ['radv_ps5_u64_add', 'radv_ps5_align_checked', 'radv_ps5_memory_request_valid'])
    extracted += function(cs, 'radv_ps5_cs_grow') + function(cs, 'radv_ps5_count_streams')
    out = args.out.resolve()
    require(not out.exists(), 'Use a fresh output directory')
    out.mkdir(parents=True)
    (out / 'sizes.c').write_text(PREFIX + extracted + MAIN)
    proc = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', str(out / 'sizes.c'), '-o', str(out / 'sizes.exe')], capture_output=True)
    (out / 'compile.private.log').write_bytes(proc.stdout + proc.stderr)
    require(proc.returncode == 0, proc.stderr.decode(errors='replace')[-3500:])
    run = subprocess.run([str(out / 'sizes.exe')], capture_output=True)
    (out / 'run.private.log').write_bytes(run.stdout + run.stderr)
    require(run.returncode == 0, run.stderr.decode(errors='replace')[-3500:])
    result = json.loads(run.stdout)
    result.update(console_execution=False, driver_library_loaded=False, CI=False)
    (out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
