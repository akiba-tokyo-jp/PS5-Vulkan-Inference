#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual BO zeroing and command overwrite paths with class-specific proof checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from build_checks import require
from pc_fixture import ROOT, composed, function, run
from pc_initialization import check_model

PREFIX = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"initialization:%d %s\n",__LINE__,#x);exit(1);}}while(0)
#define VK_SUCCESS 0
#define VK_ERROR_DEVICE_LOST (-4)
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define VK_ERROR_OUT_OF_DEVICE_MEMORY (-2)
#define VK_ERROR_INVALID_OPAQUE_CAPTURE_ADDRESS (-3)
typedef int VkResult;
enum radeon_bo_domain {RADEON_DOMAIN_VRAM=1,RADEON_DOMAIN_GTT=2};
enum radeon_bo_flag {RADEON_FLAG_ZERO_VRAM=1,RADEON_FLAG_32BIT=2,RADEON_FLAG_REPLAYABLE=4,RADEON_FLAG_VIRTUAL=8};
#define p_atomic_inc_return(p) (++*(p))
#define p_atomic_add(p,n) (*(p)+=(n))
struct radv_ps5_memory {uint8_t *cpu;uint64_t bytes;int64_t physical;bool cleanup_failed;};
struct radeon_winsys {int unused;};
struct radeon_winsys_bo {uint64_t va,size,obj_id;bool is_local,use_global_list;unsigned initial_domain;};
struct radv_ps5_queue {bool lost;};
struct radv_ps5_winsys {struct radeon_winsys base;struct radv_ps5_queue *queue;uint64_t allocated_vram,allocated_gtt;};
struct radv_ps5_bo {struct radeon_winsys_bo base;struct radv_ps5_memory memory;struct radv_ps5_winsys *ws;unsigned flags;bool sparse;};
static struct radv_ps5_bo object;static unsigned char backing[8192];
static uint64_t radv_ps5_next_obj_id,radv_ps5_allocated_bytes;static unsigned flushes,metadata_frees;
static bool fail_metadata,fail_allocation,retained_allocation;static uint64_t flushed_bytes;
static void *pc_calloc(size_t n,size_t size) {CHECK(n==1 && size==sizeof(object));if(fail_metadata)return NULL;memset(&object,0,sizeof(object));return &object;}
static void pc_free(void *p) {CHECK(p==&object);metadata_frees++;}
#define calloc pc_calloc
#define free pc_free
static struct radv_ps5_winsys *radv_ps5_winsys(struct radeon_winsys *ws) {return (void *)ws;}
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) {return q->lost;}
static bool allocate(uint64_t size,struct radv_ps5_memory *m) {
 CHECK(size<=4097);*m=(struct radv_ps5_memory){.cpu=backing,.bytes=(size+63)&~UINT64_C(63),.physical=7};
 if(fail_allocation) {m->cleanup_failed=retained_allocation;if(!retained_allocation)*m=(struct radv_ps5_memory){.physical=-1};return false;}
 return true;
}
static bool radv_ps5_memory_alloc(uint64_t n,unsigned alignment,bool window,struct radv_ps5_memory *m) {(void)alignment;(void)window;return allocate(n,m);}
static bool radv_ps5_memory_alloc_replayable(uint64_t n,unsigned alignment,bool window,uint64_t address,struct radv_ps5_memory *m) {(void)alignment;(void)window;(void)address;return allocate(n,m);}
static bool radv_ps5_vrange_reserve(uint64_t n,bool window,bool replay,uint64_t address,struct radv_ps5_memory *m) {(void)window;(void)replay;(void)address;return allocate(n,m);}
static void radv_ps5_cpu_flush(const void *at,size_t bytes) {CHECK(at==backing);flushes++;flushed_bytes=bytes;}
struct ac_cmdbuf {uint32_t *buf;unsigned cdw,max_dw;};
struct radv_ps5_cs_chunk {uint32_t *words;unsigned cdw;};
struct util_dynarray {struct radv_ps5_cs_chunk *data;unsigned count;};
struct radv_ps5_cs {struct ac_cmdbuf base;struct util_dynarray chunks;unsigned words_in_chunks;};
static struct radv_ps5_cs *radv_ps5_cs(struct ac_cmdbuf *cs) {return (void *)cs;}
#define util_dynarray_foreach(a,t,n) for(t *n=(a)->data;n<(a)->data+(a)->count;n++)
'''
MAIN = r'''
int main(void) {
 struct radv_ps5_queue queue={0};struct radv_ps5_winsys ws={.queue=&queue};
 unsigned sizes[]={1,4,63,64,65,255,1024,4096,4097};uint64_t cases=0;
 for(unsigned domain=1;domain<=3;domain++)for(unsigned flags=0;flags<16;flags++)for(unsigned s=0;s<9;s++) {
  unsigned size=sizes[s];memset(backing,0xa5,sizeof(backing));flushes=metadata_frees=0;flushed_bytes=0;
  struct radeon_winsys_bo *out=(void *)1;
  CHECK(radv_ps5_buffer_create(&ws.base,size,64,domain,flags,0,0,&out)==0 && out==&object.base);
  bool zero=!(flags&RADEON_FLAG_VIRTUAL) && ((flags&RADEON_FLAG_ZERO_VRAM) || (domain&RADEON_DOMAIN_GTT));
  CHECK(flushes==zero && (!zero || flushed_bytes==size));
  for(unsigned i=0;i<sizeof(backing);i++)CHECK(backing[i]==(zero && i<size?0:0xa5));cases++;
 }
 for(unsigned mode=0;mode<4;mode++) {
  queue.lost=mode==0;fail_metadata=mode==1;fail_allocation=mode>=2;retained_allocation=mode==3;
  flushes=metadata_frees=0;radv_ps5_allocated_bytes=ws.allocated_gtt=0;struct radeon_winsys_bo *out=(void *)1;
  CHECK(radv_ps5_buffer_create(&ws.base,64,64,RADEON_DOMAIN_GTT,0,0,0,&out)!=0 && !out && !flushes);
  if(mode==3)CHECK(!metadata_frees && radv_ps5_allocated_bytes==64 && ws.allocated_gtt==64);cases++;
 }
 uint32_t input[128],destination[256],reference[256];struct radv_ps5_cs streams[4];struct ac_cmdbuf *pointers[4];
 struct radv_ps5_cs_chunk chunks[4][2];uint64_t written=0;
 for(unsigned cycle=0;cycle<10000;cycle++) {
  for(unsigned i=0;i<128;i++)input[i]=cycle*128+i;
  unsigned expected=0;
  for(unsigned i=0;i<4;i++) {
   unsigned a=(cycle+i)%8,b=(cycle+i*3)%8,c=(cycle+i*7)%8;
   chunks[i][0]=(struct radv_ps5_cs_chunk){input+i*24,a};chunks[i][1]=(struct radv_ps5_cs_chunk){input+i*24+8,b};
   streams[i]=(struct radv_ps5_cs){.base={input+i*24+16,c,8},.chunks={chunks[i],2},.words_in_chunks=a+b};pointers[i]=&streams[i].base;
   CHECK(radv_ps5_cs_words(&streams[i])==a+b+c);
   for(unsigned j=0;j<a;j++)reference[expected++]=input[i*24+j];
   for(unsigned j=0;j<b;j++)reference[expected++]=input[i*24+8+j];
   for(unsigned j=0;j<c;j++)reference[expected++]=input[i*24+16+j];
  }
  memset(destination,0xa5,sizeof(destination));
  uint32_t *end=radv_ps5_copy_streams(destination,pointers,4);
  CHECK(end==destination+expected && !memcmp(destination,reference,expected*4));
  for(unsigned j=expected;j<256;j++)CHECK(destination[j]==0xa5a5a5a5u);written+=expected;
 }
 printf("{\"actual_BO_zero_class_cases\":432,\"actual_BO_failure_cases\":4,\"actual_stream_overwrite_cycles\":10000,\"copied_words_checked\":%"PRIu64",\"required_clear_removed\":false}\n",written);CHECK(cases==436);return 0;
}
'''


def main(args):
    model = check_model()
    child = subprocess.run([sys.executable, '-B', '-O', str(Path(__file__).resolve()), '--model-only'],
                           capture_output=True, text=True, timeout=60)
    require(child.returncode == 0 and json.loads(child.stdout) == model, child.stderr or 'Model differs under -O')
    bo_rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_bo.c'
    cs_rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_cs.c'
    bo, notice = composed(args.composed_source, bo_rel)
    cs, cs_notice = composed(args.composed_source, cs_rel)
    body = function(bo, 'radv_ps5_buffer_create') + function(cs, 'radv_ps5_cs_words') + function(cs, 'radv_ps5_copy_streams')
    run(args, 't03-initialization', notice + '\n' + cs_notice + '\n' + PREFIX + body + MAIN,
        {'bo': args.composed_source / bo_rel, 'cs': args.composed_source / cs_rel,
         'model': ROOT / 'driver/mesa/pc_initialization.py'},
        {'clean_state_model_normal_and_optimized': model,
         'admission': 'Existing private command writes already avoid BO zeroing; no newly redundant required clear proved'})


if __name__ == '__main__':
    if sys.argv[1:] == ['--model-only']:
        print(json.dumps(check_model()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ['composed-source', 'clang', 'out']:
            parser.add_argument('--' + name, type=Path, required=True)
        main(parser.parse_args())
