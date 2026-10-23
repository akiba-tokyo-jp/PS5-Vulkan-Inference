#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually check actual imported/placed mapping functions with CPU stubs."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require
from check_memory_sizes import function

PREFIX = r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"mapping fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
typedef int VkResult;
#define VK_SUCCESS 0
#define VK_ERROR_DEVICE_LOST (-4)
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define VK_ERROR_INVALID_EXTERNAL_HANDLE (-1000072003)
#define RADEON_DOMAIN_GTT 2
#define RADV_PS5_PAGE_BYTES UINT64_C(16384)
#define RADV_PS5_GPU_ADDRESS_LIMIT (UINT64_C(1)<<47)
#define PS5_KERNEL_PROT_CPU_READ 1
#define PS5_KERNEL_PROT_CPU_WRITE 2
#define PS5_KERNEL_MAP_FIXED 1
#define PS5_KERNEL_PAGE_SIZE 16384
struct radv_ps5_memory {uint8_t *cpu;uint64_t bytes;int64_t physical;uint32_t granule,granules;bool window_replay,cleanup_failed;};
struct radeon_winsys {int unused;};
struct radeon_winsys_bo {uint64_t va,size,obj_id;bool is_local,use_global_list;int initial_domain;};
struct radv_ps5_queue {bool lost;};
struct radv_ps5_winsys {struct radeon_winsys base;struct radv_ps5_queue *queue;};
struct radv_ps5_bo {struct radeon_winsys_bo base;struct radv_ps5_memory memory;struct radv_ps5_winsys *ws;bool imported;};
static uint64_t radv_ps5_next_obj_id;
static unsigned grants,allocations,frees,maps,cleanup,cases;
static bool allocate_ok=true,grant_ok=true,wrong_address;
static int map_result;
static struct radv_ps5_bo storage;
static struct radv_ps5_winsys *radv_ps5_winsys(struct radeon_winsys *p) {return (struct radv_ps5_winsys *)p;}
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) {return q->lost;}
static void *test_calloc(size_t count,size_t bytes) {CHECK(count==1&&bytes==sizeof(storage));allocations++;storage=(struct radv_ps5_bo){0};return allocate_ok?&storage:NULL;}
#define calloc test_calloc
#define free(p) ((void)(p),frees++)
#define p_atomic_inc_return(p) (++*(p))
static bool radv_ps5_memory_grant_gpu(void *p,uint64_t bytes) {CHECK(p&&bytes);grants++;return grant_ok;}
static int sceKernelMapDirectMemory(void **p,uint64_t bytes,int prot,int flags,int64_t physical,uint64_t alignment) {CHECK(*p&&bytes&&prot==3&&flags==1&&physical>=0&&alignment==16384);maps++;if(wrong_address)*p=(void *)0xc000;return map_result;}
static bool radv_ps5_memory_unmap_at_checked(void *p,uint64_t bytes,bool reserve) {CHECK(p==(void *)0xc000&&bytes==32768&&!reserve);cleanup++;return true;}
static void reset(void) {grants=allocations=frees=maps=cleanup=0;allocate_ok=grant_ok=true;wrong_address=false;map_result=0;cases++;}
'''

MAIN = r'''
int main(void) {
 struct radv_ps5_queue queue={0};struct radv_ps5_winsys ws={.queue=&queue};struct radeon_winsys_bo *out;
 const uint64_t invalid[][2]={{0,32768},{0x4000,0},{0x4001,32768},{0x4000,32769},{RADV_PS5_GPU_ADDRESS_LIMIT,16384},{RADV_PS5_GPU_ADDRESS_LIMIT-16384,32768}};
 for(unsigned i=0;i<6;i++) {reset();out=(void *)1;CHECK(radv_ps5_buffer_from_ptr(&ws.base,(void *)(uintptr_t)invalid[i][0],invalid[i][1],0,&out)==VK_ERROR_INVALID_EXTERNAL_HANDLE&&!out&&!grants&&!allocations);}
 reset();allocate_ok=false;CHECK(radv_ps5_buffer_from_ptr(&ws.base,(void *)0x4000,32768,0,&out)==VK_ERROR_OUT_OF_HOST_MEMORY&&!out&&!grants&&allocations==1&&!frees);
 reset();grant_ok=false;CHECK(radv_ps5_buffer_from_ptr(&ws.base,(void *)0x4000,32768,0,&out)==VK_ERROR_INVALID_EXTERNAL_HANDLE&&!out&&grants==1&&frees==1&&!maps);
 reset();CHECK(radv_ps5_buffer_from_ptr(&ws.base,(void *)0x4000,32768,0,&out)==VK_SUCCESS&&out==&storage.base&&storage.imported&&storage.memory.physical==-1&&storage.base.va==0x4000&&storage.memory.cpu==(void *)0x4000&&grants==1&&!frees);
 reset();queue.lost=true;CHECK(radv_ps5_buffer_from_ptr(&ws.base,(void *)0x4000,32768,0,&out)==VK_ERROR_DEVICE_LOST&&!out&&!grants&&!allocations);queue.lost=false;
 struct radv_ps5_memory m={.cpu=(void *)0x10000,.bytes=32768,.physical=7};
 reset();CHECK(radv_ps5_memory_map_at(&m,(void *)0x4000)&&maps==1&&!cleanup&&m.cpu==(void *)0x10000);
 reset();map_result=1;CHECK(!radv_ps5_memory_map_at(&m,(void *)0x4000)&&maps==1&&!cleanup&&m.cpu==(void *)0x10000);
 reset();wrong_address=true;CHECK(!radv_ps5_memory_map_at(&m,(void *)0x4000)&&maps==1&&cleanup==1&&m.physical==7&&m.cpu==(void *)0x10000);
 for(unsigned i=0;i<6;i++) {reset();struct radv_ps5_memory bad=m;void *address=(void *)0x4000;
  if(i==0)bad.physical=-1;if(i==1)bad.cleanup_failed=true;if(i==2)address=NULL;if(i==3)address=(void *)0x4001;if(i==4)address=(void *)(uintptr_t)(RADV_PS5_GPU_ADDRESS_LIMIT-16384);if(i==5)bad.bytes=0;
  CHECK(!radv_ps5_memory_map_at(&bad,address)&&!maps&&!cleanup);
 }
 printf("{\"actual_mapping_scenarios\":%u,\"metadata_failure_precedes_permission_change\":true,\"import_ownership_preserved\":true,\"placed_gpu_va_unchanged\":true}\n",cases);
}
'''


def main(args):
    base = args.source / 'src/amd/vulkan/winsys/ps5'
    selected = function((base / 'radv_ps5_bo.c').read_text(), 'radv_ps5_buffer_from_ptr')
    selected += function((base / 'radv_ps5_platform.c').read_text(), 'radv_ps5_memory_map_at')
    out = args.out.resolve()
    require(not out.exists(), 'Use a fresh output directory')
    out.mkdir(parents=True)
    (out / 'mapping.c').write_text(PREFIX + selected + MAIN)
    proc = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', str(out / 'mapping.c'), '-o', str(out / 'mapping.exe')], capture_output=True)
    (out / 'compile.private.log').write_bytes(proc.stdout + proc.stderr)
    require(proc.returncode == 0, proc.stderr.decode(errors='replace')[-3500:])
    run = subprocess.run([str(out / 'mapping.exe')], capture_output=True)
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
