#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually exercise actual PS5 heap-query and generic APU budget control flow."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require
from check_memory_sizes import function

PREFIX = r'''
/* Extracted upstream functions: Copyright Mesa contributors, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#define RADV_PS5 1
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define ROUND_DOWN_TO(v,a) ((v)/(a)*(a))
#define RADV_HEAP_VRAM_VIS 2
#define RADV_HEAP_GTT 1
#define VK_MEMORY_HEAP_DEVICE_LOCAL_BIT 1
#define CHECK(x) do {if(!(x)){fprintf(stderr,"budget fixture: %s at %d\n",#x,__LINE__);exit(1);}}while(0)
struct radeon_winsys_heap_info {uint64_t allocated_vram,vram_usage,allocated_vram_vis,vram_vis_usage,allocated_gtt,gtt_usage;};
typedef struct {struct {uint64_t size;unsigned flags;} memoryHeaps[2];} VkPhysicalDeviceMemoryProperties;
typedef struct {uint64_t heapBudget[2],heapUsage[2];} VkPhysicalDeviceMemoryBudgetPropertiesEXT;
struct radv_instance {struct {struct {bool enable_unified_heap_on_apu;} performance;} drirc;};
struct radv_physical_device {VkPhysicalDeviceMemoryProperties memory_properties;struct {bool has_dedicated_vram;uint64_t gart_page_size;} info;unsigned heaps;};
static uint64_t pool,available,driver;
static void radv_ps5_winsys_heap_usage(uint64_t *p,uint64_t *a,uint64_t *d) {*p=pool;*a=available;*d=driver;}
'''

MAIN = r'''
int main(void) {
 struct radv_physical_device p={0};struct radv_instance instance={0};struct radeon_winsys_heap_info reference,info;
 pool=UINT64_C(12)<<30;available=UINT64_C(7)<<30;driver=UINT64_C(3)<<30;
 control_query(&p,&reference);radv_query_heap_info(&p,&info);
 CHECK(reference.allocated_vram+reference.allocated_vram_vis==driver*2);
 CHECK(info.allocated_vram+info.allocated_vram_vis+info.allocated_gtt==driver);
 CHECK(info.vram_vis_usage+info.gtt_usage==pool-available);
 uint64_t seed=7;unsigned cases=0;
 for(unsigned i=0;i<10000;i++) {
  seed=seed*UINT64_C(6364136223846793005)+1;
  pool=(UINT64_C(1)+(seed%16384))*16384;available=(seed>>17)%(pool+16385);driver=(seed>>7)%(pool+1);
  radv_query_heap_info(&p,&info);
  CHECK(info.allocated_vram+info.allocated_vram_vis+info.allocated_gtt==driver);
  CHECK(info.vram_vis_usage+info.gtt_usage==pool-MIN2(pool,available));
  for(unsigned unified=0;unified<2;unified++) {
   instance.drirc.performance.enable_unified_heap_on_apu=unified;
   p.heaps=unified?RADV_HEAP_VRAM_VIS:RADV_HEAP_GTT|RADV_HEAP_VRAM_VIS;p.info.gart_page_size=16384;
   if(unified){p.memory_properties.memoryHeaps[0].size=pool;p.memory_properties.memoryHeaps[0].flags=1;}
   else {p.memory_properties.memoryHeaps[0].size=(pool/3/16384)*16384;p.memory_properties.memoryHeaps[0].flags=0;p.memory_properties.memoryHeaps[1].size=pool-p.memory_properties.memoryHeaps[0].size;p.memory_properties.memoryHeaps[1].flags=1;}
   VkPhysicalDeviceMemoryBudgetPropertiesEXT budget={0};actual_apu_budget(&p,&instance,info,&budget);
   uint64_t usage=budget.heapUsage[0]+budget.heapUsage[1];
   uint64_t expected_free=pool-MIN2(pool,MAX2(driver,pool-MIN2(pool,available)));
   CHECK(usage==driver&&budget.heapBudget[0]+budget.heapBudget[1]==driver+expected_free);
   CHECK(budget.heapBudget[0]>=budget.heapUsage[0]&&budget.heapBudget[1]>=budget.heapUsage[1]);cases++;
  }
 }
 /* An unavailable capacity query returns zero available, conservatively full. */
 pool=UINT64_C(1024)*16384;available=0;driver=32768;radv_query_heap_info(&p,&info);CHECK(info.vram_vis_usage==pool);
 printf("{\"actual_apu_budget_layout_cases\":%u,\"control_double_count_reproduced\":true,\"physical_driver_bytes_counted_once\":true,\"advertised_heap_layout_unchanged\":true}\n",cases);
}
'''


def apu_branch(text):
    start = text.index('   if (!pdev->info.has_dedicated_vram) {', text.index('radv_get_memory_budget_properties('))
    begin = text.index('{', start)
    at, depth = begin + 1, 1
    while depth:
        depth += (text[at] == '{') - (text[at] == '}')
        at += 1
    return text[start:at]


def main(args):
    rel = 'src/amd/vulkan/radv_physical_device.c'
    control = (args.control / rel).read_text()
    candidate = (args.source / rel).read_text()
    selected = function(control, 'radv_query_heap_info').replace('radv_query_heap_info', 'control_query')
    selected += function(candidate, 'radv_query_heap_info')
    selected += 'static void actual_apu_budget(struct radv_physical_device *pdev,const struct radv_instance *instance,struct radeon_winsys_heap_info heap_info,VkPhysicalDeviceMemoryBudgetPropertiesEXT *memoryBudget) {\n'
    selected += apu_branch(candidate) + '\n}\n'
    out = args.out.resolve()
    require(not out.exists(), 'Use a fresh output directory')
    out.mkdir(parents=True)
    (out / 'budget.c').write_text(PREFIX + selected + MAIN)
    proc = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', str(out / 'budget.c'), '-o', str(out / 'budget.exe')], capture_output=True)
    (out / 'compile.private.log').write_bytes(proc.stdout + proc.stderr)
    require(proc.returncode == 0, proc.stderr.decode(errors='replace')[-3500:])
    run = subprocess.run([str(out / 'budget.exe')], capture_output=True)
    (out / 'run.private.log').write_bytes(run.stdout + run.stderr)
    require(run.returncode == 0, run.stderr.decode(errors='replace')[-3500:])
    result = json.loads(run.stdout)
    result.update(console_execution=False, driver_library_loaded=False, CI=False)
    (out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['control', 'source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
