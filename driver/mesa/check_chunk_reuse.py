#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually check actual CPU recording-chunk reuse; no GPU is involved."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require
from check_memory_sizes import function

PREFIX=r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"chunk fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
#define VK_SUCCESS 0
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define RADV_PS5_CS_REUSE_MAX_BYTES (2u*1024*1024)
struct ac_cmdbuf {uint32_t *buf;uint32_t max_dw,cdw,reserved_dw;};
struct radv_ps5_cs_chunk {uint32_t *words;uint32_t cdw,max_dw;bool starts_submission;};
struct util_dynarray {struct radv_ps5_cs_chunk data[32];unsigned count;};
struct radv_ps5_cs {struct ac_cmdbuf base;struct util_dynarray chunks;struct radv_ps5_cs_chunk reusable_chunks[4];
 unsigned reusable_count;uint32_t reusable_bytes,words_in_chunks,split_at;bool buf_starts_submission;int status;};
static struct radv_ps5_cs *radv_ps5_cs(struct ac_cmdbuf *p){return (struct radv_ps5_cs*)p;}
#define util_dynarray_foreach(a,t,p) for(t *p=(a)->data;p<(a)->data+(a)->count;p++)
static void util_dynarray_clear(struct util_dynarray *a){a->count=0;}
static void util_dynarray_fini(struct util_dynarray *a){a->count=0;}
static unsigned allocations,live;static bool fail;
static void *tracked_malloc(size_t n){if(fail)return NULL;void *p=malloc(n);CHECK(p);allocations++;live++;return p;}
static void tracked_free(void *p){if(p){CHECK(live);live--;free(p);}}
#define malloc tracked_malloc
#define free tracked_free
'''
MAIN=r'''
static struct radv_ps5_cs *create(void){struct radv_ps5_cs *cs=malloc(sizeof(*cs));memset(cs,0,sizeof(*cs));CHECK(radv_ps5_cs_alloc(cs,262144));return cs;}
static void grow(struct radv_ps5_cs *cs,uint32_t n){CHECK(cs->chunks.count<32);cs->chunks.data[cs->chunks.count++]=(struct radv_ps5_cs_chunk){cs->base.buf,cs->base.cdw,cs->base.max_dw,true};CHECK(radv_ps5_cs_alloc(cs,n));}
int main(void){
 struct radv_ps5_cs *cs=create();grow(cs,262144);grow(cs,262144);
 radv_ps5_cs_reset(&cs->base);CHECK(cs->reusable_count==2&&cs->reusable_bytes==2*1024*1024&&live==4);
 unsigned before=allocations;
 for(unsigned i=0;i<10000;i++){
  CHECK(!cs->base.cdw&&!cs->base.reserved_dw&&!cs->buf_starts_submission&&!cs->split_at);
  cs->base.buf[0]=0xdeadbeef;cs->base.cdw=1;grow(cs,262144);CHECK(cs->base.cdw==0);grow(cs,262144);
  cs->status=-4;cs->words_in_chunks=2;cs->split_at=1;cs->buf_starts_submission=true;radv_ps5_cs_reset(&cs->base);
  CHECK(cs->status==VK_SUCCESS&&!cs->words_in_chunks&&cs->reusable_bytes==2*1024*1024&&live==4);
 }
 CHECK(allocations==before);radv_ps5_cs_destroy(&cs->base);CHECK(!live);
 cs=create();
 for(unsigned i=0;i<16;i++){uint32_t size=4096u<<(i%8);struct radv_ps5_cs_chunk chunk={.words=malloc(size*4),.max_dw=size};radv_ps5_cs_recycle(cs,&chunk);
 CHECK(cs->reusable_count<=4&&cs->reusable_bytes<=RADV_PS5_CS_REUSE_MAX_BYTES);}
 radv_ps5_cs_trim_reusable(cs);CHECK(!cs->reusable_count&&!cs->reusable_bytes&&live==2);
 struct radv_ps5_cs_chunk small={.words=malloc(128*4),.max_dw=128},large={.words=malloc(256*4),.max_dw=256};
 radv_ps5_cs_recycle(cs,&large);radv_ps5_cs_recycle(cs,&small);uint32_t *original=cs->base.buf;
 CHECK(radv_ps5_cs_alloc(cs,64)&&cs->base.buf==small.words&&cs->base.max_dw==128&&cs->reusable_bytes==256*4);free(original);
 original=cs->base.buf;fail=true;CHECK(!radv_ps5_cs_alloc(cs,1024)&&cs->base.buf==original);fail=false;
 struct radv_ps5_cs_chunk huge={.words=malloc((RADV_PS5_CS_REUSE_MAX_BYTES+4)),.max_dw=RADV_PS5_CS_REUSE_MAX_BYTES/4+1};
 unsigned old_count=cs->reusable_count;radv_ps5_cs_recycle(cs,&huge);CHECK(cs->reusable_count==old_count);
 radv_ps5_cs_destroy(&cs->base);CHECK(!live);
 cs=create();cs->words_in_chunks=UINT32_MAX-32;
 struct radv_ps5_cs_chunk cached={.words=malloc(81920*4),.max_dw=81920};radv_ps5_cs_recycle(cs,&cached);
 original=cs->base.buf;CHECK(radv_ps5_cs_alloc(cs,32)&&cs->base.max_dw==32&&cs->reusable_count==1);free(original);
 original=cs->base.buf;before=allocations;CHECK(!radv_ps5_cs_alloc(cs,33)&&cs->base.buf==original&&allocations==before);
 cs->words_in_chunks=UINT32_MAX;cs->base.cdw=1;CHECK(!radv_ps5_cs_alloc(cs,1)&&cs->base.buf==original);
 radv_ps5_cs_destroy(&cs->base);CHECK(!live);
 puts("{\"actual_record_reset_cycles\":10000,\"warm_chunk_heap_allocations\":0,\"max_retained_bytes_per_stream\":2097152,\"extra_lifecycle_cases\":25,\"GPU_calls\":0}");
}
'''


def main(args):
    text=args.patched_source.read_text()
    names=['radv_ps5_cs_trim_reusable','radv_ps5_cs_recycle','radv_ps5_cs_alloc','radv_ps5_cs_free_chunks',
           'radv_ps5_cs_destroy','radv_ps5_cs_reset']
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'chunk.c').write_text(PREFIX+''.join(function(text,name) for name in names)+MAIN)
    compile=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(out/'chunk.c'),'-o',str(out/'chunk.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'chunk.exe')],capture_output=True)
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
