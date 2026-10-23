#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual buffer/opaque bind functions and a transactional coalescing prototype."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from build_checks import require
from pc_fixture import ROOT, pinned, function, run
from pc_sparse_transaction import check_model

PREFIX = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"sparse:%d %s\n",__LINE__,#x);exit(1);}}while(0)
#define VK_SUCCESS 0
#define VK_NULL_HANDLE NULL
#define VK_FROM_HANDLE(t,n,h) struct t *n=(h)
typedef int VkResult;
typedef uint64_t VkDeviceSize;
struct radv_device {int unused;};
struct radv_device_memory {void *bo;};
struct radv_buffer {struct {int base;} vk;void *bo;};
struct radv_image {struct {int base;} vk;struct {void *bo;} bindings[1];};
typedef struct {uint64_t resourceOffset,size;struct radv_device_memory *memory;uint64_t memoryOffset;unsigned flags;} VkSparseMemoryBind;
typedef struct {struct radv_buffer *buffer;uint32_t bindCount;VkSparseMemoryBind *pBinds;} VkSparseBufferMemoryBindInfo;
typedef struct {struct radv_image *image;uint32_t bindCount;VkSparseMemoryBind *pBinds;} VkSparseImageOpaqueMemoryBindInfo;
static struct radv_device_memory *radv_device_memory_from_handle(struct radv_device_memory *h) {return h;}
static uint64_t pages[64];static unsigned calls,fail_call;
static VkResult radv_bo_virtual_bind(struct radv_device *d,int *base,void *bo,uint64_t start,uint64_t size,void *memory,uint64_t offset) {
 CHECK(d && base && bo && start+size<=64);calls++;
 if(calls==fail_call)return -4;
 for(uint64_t i=0;i<size;i++)pages[start+i]=memory?((uintptr_t)memory*1000+offset+i):0;
 return VK_SUCCESS;
}
'''
MAIN = r'''
int main(void) {
 struct radv_device dev={0};struct radv_buffer buffer={.bo=(void *)1};struct radv_image image={.bindings={{(void *)1}}};
 struct radv_device_memory memory={.bo=(void *)2};VkSparseMemoryBind binds[16];uint64_t reference[64];
 uint64_t checks=0,original_calls=0,candidate_calls=0;
 for(unsigned cohort=0;cohort<10000;cohort++) {
  for(unsigned i=0;i<16;i++)binds[i]=(VkSparseMemoryBind){.resourceOffset=i,.size=1,
   .memory=((cohort+i)%11)?&memory:NULL,.memoryOffset=i,.flags=((cohort+i)%17==0)};
  VkSparseImageOpaqueMemoryBindInfo opaque={&image,16,binds};VkSparseBufferMemoryBindInfo linear={&buffer,16,binds};
  memset(pages,0xff,sizeof(pages));calls=fail_call=0;CHECK(radv_sparse_image_opaque_bind_memory(&dev,&opaque)==0);
  memcpy(reference,pages,sizeof(pages));original_calls+=calls;CHECK(calls==16);
  memset(pages,0xff,sizeof(pages));calls=0;CHECK(pc_sparse_opaque_candidate(&dev,&opaque)==0);
  CHECK(!memcmp(reference,pages,sizeof(pages)) && calls<=16);candidate_calls+=calls;
  memset(pages,0xff,sizeof(pages));calls=0;CHECK(radv_sparse_buffer_bind_memory(&dev,&linear)==0);
  CHECK(!memcmp(reference,pages,sizeof(pages)));checks++;
 }
 for(unsigned fail=1;fail<=16;fail++) {VkSparseImageOpaqueMemoryBindInfo opaque={&image,16,binds};calls=0;fail_call=fail;
  CHECK(radv_sparse_image_opaque_bind_memory(&dev,&opaque)==-4 && calls==fail);checks++;}
 printf("{\"actual_map_comparison_cohorts\":10000,\"actual_opaque_failure_prefix_cases\":16,\"comparisons\":%"PRIu64",\"opaque_service_calls\":%"PRIu64",\"candidate_service_calls\":%"PRIu64"}\n",checks,original_calls,candidate_calls);return 0;
}
'''


def main(args):
    model = check_model()
    child = subprocess.run([sys.executable, '-B', '-O', str(Path(__file__).resolve()), '--model-only'],
                           capture_output=True, text=True, timeout=60)
    require(child.returncode == 0 and json.loads(child.stdout) == model, child.stderr or 'Model differs under -O')
    rel = 'src/amd/vulkan/radv_queue.c'
    source, notice = pinned(args.mesa_source, rel)
    candidate = ROOT / 'driver/mesa/fixtures/pc_sparse_opaque_candidate.c'
    body = function(source, 'radv_sparse_buffer_bind_memory') + function(source, 'radv_sparse_image_opaque_bind_memory')
    run(args, 'm07-sparse-transactions', notice + '\n#include <inttypes.h>\n' + PREFIX + body + candidate.read_text() + MAIN,
        {'queue': args.mesa_source / rel, 'candidate': candidate,
         'model': ROOT / 'driver/mesa/pc_sparse_transaction.py'},
        {'transaction_model_normal_and_optimized': model, 'candidate_activation': 'Offline prototype only; absent production prior-map journal'})


if __name__ == '__main__':
    if sys.argv[1:] == ['--model-only']:
        print(json.dumps(check_model()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ['mesa-source', 'clang', 'out']:
            parser.add_argument('--' + name, type=Path, required=True)
        main(parser.parse_args())
