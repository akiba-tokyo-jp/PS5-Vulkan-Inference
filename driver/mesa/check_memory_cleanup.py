#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fail actual memory cleanup and BO accounting stages with CPU-only stubs."""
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
#define CHECK(x) do {if(!(x)){fprintf(stderr,"cleanup fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
typedef int simple_mtx_t;
static void simple_mtx_lock(simple_mtx_t *p) {(void)p;}
static void simple_mtx_unlock(simple_mtx_t *p) {(void)p;}
struct radv_ps5_memory {uint8_t *cpu;uint64_t bytes;int64_t physical;uint32_t granule,granules;bool window_replay,cleanup_failed;};
static struct radv_ps5_memory radv_ps5_first_cleanup_failure;
static bool radv_ps5_cleanup_failure_recorded;
static simple_mtx_t radv_ps5_cleanup_lock;
static void (*radv_ps5_platform_error_callback)(void *);
static void *radv_ps5_platform_error_data;
static unsigned unmaps,releases,reserves,gives,faults,frees;
static int unmap_result,release_result,reserve_result;
static bool wrong_address;
static int radv_ps5_region,radv_ps5_window_replay,radv_ps5_window;
#define PS5_KERNEL_MAP_FIXED 1
#define RADV_PS5_PAGE_BYTES 16384
#define RADV_PS5_LARGE_BYTES UINT64_C(0x200000)
#define RADV_PS5_GPU_ADDRESS_LIMIT (UINT64_C(1)<<47)
#define RADV_PS5_WINDOW_BASE (UINT64_C(2)<<32)
#define RADV_PS5_WINDOW_BYTES (UINT64_C(1)<<32)
#define RADV_PS5_REGION_BASE UINT64_C(0x4000000000)
#define PS5_KERNEL_DIRECT_ALIGNMENT 16384
#define RADV_PS5_DIRECT_TYPE 12
#define RADV_PS5_PROTECTION 15
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define DIV_ROUND_UP(n,d) (((n)+(d)-1)/(d))
#define PS5_KERNEL_PAGE_SIZE RADV_PS5_PAGE_BYTES
static unsigned direct_allocations,direct_maps;
static int allocation_result,mapping_result;
static bool invalid_mapping;
static uint64_t align64(uint64_t value,uint64_t alignment) {return (value+alignment-1)&~(alignment-1);}
static uint64_t util_next_power_of_two64(uint64_t value) {uint64_t result=1;while(result<value)result*=2;return result;}
static int64_t sceKernelGetDirectMemorySize(void) {return UINT64_C(1)<<32;}
static int sceKernelAllocateDirectMemory(int64_t start,int64_t end,uint64_t bytes,uint64_t alignment,int type,int64_t *physical) {CHECK(start==0&&end>0&&bytes&&alignment&&type==12);direct_allocations++;*physical=7;return allocation_result;}
static int sceKernelMapDirectMemory(void **at,uint64_t bytes,int protection,int flags,int64_t physical,uint64_t alignment) {CHECK(bytes&&protection==15&&!flags&&physical==7&&alignment);direct_maps++;if(!mapping_result&&invalid_mapping)*at=(void *)(uintptr_t)RADV_PS5_GPU_ADDRESS_LIMIT;return mapping_result;}
static uint32_t radv_ps5_granules_take(int *map,uint32_t count,uint32_t alignment) {CHECK(map&&count&&alignment);return 3;}
static bool radv_ps5_window_contains(uint64_t address,uint64_t bytes) {return address>=RADV_PS5_WINDOW_BASE&&bytes<=RADV_PS5_WINDOW_BYTES&&address-RADV_PS5_WINDOW_BASE<=RADV_PS5_WINDOW_BYTES-bytes;}
static int sceKernelMunmap(void *cpu,uint64_t bytes) {CHECK(cpu&&bytes);unmaps++;return unmap_result;}
static int sceKernelReleaseDirectMemory(int64_t physical,uint64_t bytes) {CHECK(physical>=0&&bytes);releases++;return release_result;}
static int sceKernelReserveVirtualRange(void **at,uint64_t bytes,int flags,uint64_t alignment) {CHECK(*at&&bytes&&flags==1&&alignment==16384);reserves++;if(wrong_address)*at=(void *)0x8000;return reserve_result;}
static void radv_ps5_granules_give(int *map,uint32_t first,uint32_t count) {CHECK(map);if(count){CHECK(first==3);gives++;}}
struct radeon_winsys {int unused;};
struct radeon_winsys_bo {int initial_domain;};
struct radv_ps5_queue {bool lost;};
struct radv_ps5_winsys {struct radeon_winsys base;struct radv_ps5_queue *queue;uint64_t allocated_vram,allocated_gtt;};
struct radv_ps5_bo {struct radeon_winsys_bo base;struct radv_ps5_memory memory;bool sparse,imported;void *placed;};
static uint64_t radv_ps5_allocated_bytes;
static struct radv_ps5_winsys *radv_ps5_winsys(struct radeon_winsys *p) {return (struct radv_ps5_winsys *)p;}
static struct radv_ps5_bo *radv_ps5_bo(struct radeon_winsys_bo *p) {return (struct radv_ps5_bo *)p;}
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) {return q->lost;}
#define RADV_PS5_FAULT_PLATFORM 1
#define RADEON_DOMAIN_VRAM 1
static void radv_ps5_queue_fail(struct radv_ps5_queue *q,int reason) {CHECK(reason==1);q->lost=true;faults++;}
#define p_atomic_add(p,n) (*(p)+=(n))
#define free(p) ((void)(p),frees++)
static void callback(void *p) {(void)p;faults++;}
static void reset(void) {direct_allocations=direct_maps=0;allocation_result=mapping_result=0;invalid_mapping=false;unmaps=releases=reserves=gives=faults=frees=0;unmap_result=release_result=reserve_result=0;wrong_address=false;radv_ps5_cleanup_failure_recorded=false;radv_ps5_first_cleanup_failure=(struct radv_ps5_memory){0};radv_ps5_platform_error_callback=callback;}
static struct radv_ps5_memory memory(void) {return (struct radv_ps5_memory){.cpu=(void *)0x4000,.bytes=32768,.physical=7,.granule=3,.granules=2};}
'''

MAIN = r'''
int main(void) {
 struct radv_ps5_memory m;
 reset();m=(struct radv_ps5_memory){.physical=-1};CHECK(radv_ps5_memory_free_checked(&m)&&!unmaps&&!releases);
 reset();m=memory();CHECK(radv_ps5_memory_free_checked(&m)&&!m.cpu&&m.physical==-1&&unmaps==1&&releases==1&&gives==1);
 reset();m=memory();m.cpu=NULL;CHECK(radv_ps5_memory_free_checked(&m)&&m.physical==-1&&!unmaps&&releases==1&&gives==1);
 reset();m=memory();m.cpu=NULL;release_result=1;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cleanup_failed&&m.physical==7&&!unmaps&&!gives);
 reset();m=memory();unmap_result=1;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cleanup_failed&&m.cpu&&m.physical==7&&unmaps==1&&!releases&&!gives&&faults==1);
 CHECK(radv_ps5_first_cleanup_failure.cpu==m.cpu&&radv_ps5_first_cleanup_failure.bytes==m.bytes);
 CHECK(!radv_ps5_memory_free_checked(&m)&&unmaps==1&&faults==1);
 reset();m=memory();release_result=1;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cleanup_failed&&m.physical==7&&unmaps==1&&releases==1&&!gives);
 CHECK(!radv_ps5_memory_free_checked(&m)&&unmaps==1&&releases==1);
 reset();m=memory();m.window_replay=true;CHECK(radv_ps5_memory_free_checked(&m)&&!m.cpu&&reserves==1&&!unmaps&&releases==1&&gives==1);
 reset();m=memory();m.window_replay=true;reserve_result=1;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cleanup_failed&&reserves==1&&!unmaps&&!releases&&!gives);
 reset();m=memory();m.window_replay=true;wrong_address=true;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cleanup_failed&&!releases&&!gives);
 reset();m=memory();m.window_replay=true;release_result=1;CHECK(!radv_ps5_memory_free_checked(&m)&&m.cpu&&m.cleanup_failed&&!gives);
 reset();m=memory();CHECK(radv_ps5_vrange_release_checked(&m)&&!m.cpu&&unmaps==1&&!releases&&gives==1);
 reset();m=memory();unmap_result=1;CHECK(!radv_ps5_vrange_release_checked(&m)&&m.cleanup_failed&&!gives);
 CHECK(!radv_ps5_vrange_release_checked(&m)&&unmaps==1);
 reset();CHECK(radv_ps5_memory_unmap_at_checked((void *)0x4000,32768,false)&&unmaps==1);
 reset();unmap_result=1;CHECK(!radv_ps5_memory_unmap_at_checked((void *)0x4000,32768,false)&&faults==1);
 reset();CHECK(radv_ps5_memory_unmap_at_checked((void *)0x4000,32768,true)&&reserves==1&&!unmaps);
 reset();reserve_result=1;CHECK(!radv_ps5_memory_unmap_at_checked((void *)0x4000,32768,true)&&reserves==1&&!unmaps);
 reset();wrong_address=true;CHECK(!radv_ps5_memory_unmap_at_checked((void *)0x4000,32768,true)&&!unmaps);
 struct radv_ps5_queue queue={0};struct radv_ps5_winsys ws={.queue=&queue};struct radv_ps5_bo bo;
 for(unsigned domain=0;domain<2;domain++) {
  reset();queue.lost=false;bo=(struct radv_ps5_bo){.base={.initial_domain=domain},.memory=memory()};
  ws.allocated_vram=ws.allocated_gtt=radv_ps5_allocated_bytes=32768;
  radv_ps5_buffer_destroy(&ws.base,&bo.base);CHECK(frees==1&&radv_ps5_allocated_bytes==0&&unmaps==1&&releases==1);
  CHECK((domain?ws.allocated_vram:ws.allocated_gtt)==0);
 }
 for(unsigned failure=0;failure<3;failure++) {
  reset();queue.lost=false;bo=(struct radv_ps5_bo){.base={.initial_domain=1},.memory=memory()};
  if(failure==0)unmap_result=1;if(failure==1)release_result=1;if(failure==2){bo.placed=(void *)0xc000;unmap_result=1;}
  ws.allocated_vram=radv_ps5_allocated_bytes=32768;radv_ps5_buffer_destroy(&ws.base,&bo.base);
  CHECK(!frees&&queue.lost&&bo.memory.cleanup_failed&&ws.allocated_vram==32768&&radv_ps5_allocated_bytes==32768&&!gives);
 }
 reset();queue.lost=false;bo=(struct radv_ps5_bo){.memory=memory(),.sparse=true};unmap_result=1;
 radv_ps5_buffer_destroy(&ws.base,&bo.base);CHECK(!frees&&queue.lost&&bo.memory.cleanup_failed&&!gives);
 reset();queue.lost=false;bo=(struct radv_ps5_bo){.memory=memory(),.imported=true};radv_ps5_buffer_destroy(&ws.base,&bo.base);CHECK(frees==1&&!unmaps&&!releases);
 reset();queue.lost=true;bo=(struct radv_ps5_bo){.memory=memory()};radv_ps5_buffer_destroy(&ws.base,&bo.base);CHECK(!frees&&!unmaps&&!releases);
 reset();queue.lost=false;bo=(struct radv_ps5_bo){.memory=memory(),.placed=(void *)0xc000};reserve_result=1;
 radv_ps5_buffer_unmap(&ws.base,&bo.base,true);CHECK(bo.placed==(void *)0xc000&&bo.memory.cleanup_failed&&queue.lost&&!unmaps);
 unsigned previous=reserves;radv_ps5_buffer_unmap(&ws.base,&bo.base,true);CHECK(reserves==previous);
 reset();CHECK(!radv_ps5_memory_alloc(UINT64_MAX,16384,false,&m)&&!direct_allocations&&!direct_maps);
 reset();allocation_result=1;CHECK(!radv_ps5_memory_alloc(32768,16384,false,&m)&&direct_allocations==1&&!direct_maps&&!releases&&!m.cleanup_failed);
 reset();mapping_result=1;CHECK(!radv_ps5_memory_alloc(32768,16384,false,&m)&&direct_maps==2&&releases==1&&!unmaps&&!m.cleanup_failed&&!m.cpu&&m.physical==-1);
 reset();mapping_result=1;release_result=1;CHECK(!radv_ps5_memory_alloc(32768,16384,false,&m)&&m.cleanup_failed&&m.physical==7&&!m.cpu&&direct_maps==2&&releases==1&&!unmaps);
 reset();invalid_mapping=true;unmap_result=1;CHECK(!radv_ps5_memory_alloc(32768,16384,false,&m)&&m.cleanup_failed&&m.physical==7&&unmaps==1&&!releases);
 reset();invalid_mapping=true;release_result=1;CHECK(!radv_ps5_memory_alloc(32768,16384,false,&m)&&m.cleanup_failed&&m.physical==7&&unmaps==1&&releases==1);
 puts("{\"actual_cleanup_scenarios\":32,\"retained_cleanup_retry_checks\":4,\"failed_cleanup_retains_accounting\":true,\"no_speculative_cleanup_retry\":true,\"reservation_failure_has_no_unmap_fallback\":true,\"actual_allocation_rollback_scenarios\":6}");
}
'''


def main(args):
    base = args.source / 'src/amd/vulkan/winsys/ps5'
    platform = (base / 'radv_ps5_platform.c').read_text()
    bo = (base / 'radv_ps5_bo.c').read_text()
    selected = function(platform, 'radv_ps5_cleanup_failed')
    checked = (base / 'radv_ps5_checked.h').read_text()
    selected += ''.join(function(checked, n) for n in ['radv_ps5_u64_add', 'radv_ps5_align_checked', 'radv_ps5_memory_request_valid'])
    selected += ''.join(function(platform, n) for n in ['radv_ps5_memory_free_checked', 'radv_ps5_vrange_release_checked', 'radv_ps5_memory_unmap_at_checked'])
    selected += function(bo, 'radv_ps5_buffer_destroy') + function(bo, 'radv_ps5_buffer_unmap')
    selected += function(platform, 'radv_ps5_memory_alloc')
    out = args.out.resolve()
    require(not out.exists(), 'Use a fresh output directory')
    out.mkdir(parents=True)
    (out / 'cleanup.c').write_text(PREFIX + selected + MAIN)
    proc = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-variable', str(out / 'cleanup.c'), '-o', str(out / 'cleanup.exe')], capture_output=True)
    (out / 'compile.private.log').write_bytes(proc.stdout + proc.stderr)
    require(proc.returncode == 0, proc.stderr.decode(errors='replace')[-3500:])
    run = subprocess.run([str(out / 'cleanup.exe')], capture_output=True)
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
