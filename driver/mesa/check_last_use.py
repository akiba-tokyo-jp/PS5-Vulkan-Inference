#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual trace-reader/global-wait fixture plus conservative attribution prototype."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from build_checks import require
from pc_fixture import ROOT, composed, function, pinned, run
from pc_last_use import check_model

PREFIX = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"consumer:%d: %s\n",__LINE__,#x);exit(1);}}while(0)
#define OS_TIMEOUT_INFINITE UINT64_MAX
#define U_TRACE_NO_TIMESTAMP UINT64_MAX
#define p_atomic_read(p) (*(p))
struct radeon_winsys_bo {uint64_t va;};
struct radeon_winsys {bool (*bo_wait_for_idle)(struct radeon_winsys *,struct radeon_winsys_bo *);};
struct radv_ps5_queue {uint64_t submitted_seq;};
struct radv_ps5_winsys {struct radeon_winsys base;struct radv_ps5_queue *queue;};
static uint64_t target;static unsigned wait_calls;static bool wait_success=true;
static struct radv_ps5_winsys *radv_ps5_winsys(struct radeon_winsys *w) {return (void *)w;}
static bool radv_ps5_queue_wait_seq(struct radv_ps5_queue *q,uint64_t seq,uint64_t timeout) {CHECK(q && timeout==UINT64_MAX);target=seq;wait_calls++;return wait_success;}
struct radv_physical_device {struct {unsigned clock_crystal_freq;} info;};
struct radv_device {struct radeon_winsys *ws;struct radv_physical_device *pdev;};
static struct radv_physical_device *radv_device_physical(struct radv_device *d) {return d->pdev;}
struct u_trace_context {void *pctx;};
struct radv_utrace_timestamps_bo {struct radeon_winsys_bo *bo;void *map;};
static uint64_t radv_buffer_get_va(struct radeon_winsys_bo *bo) {return bo->va;}
struct ac_cmdbuf {unsigned untouched;};
'''
MAIN = r'''
int main(void) {
 struct radv_ps5_queue q={.submitted_seq=100};struct radv_ps5_winsys ws={.queue=&q};
 ws.base.bo_wait_for_idle=radv_ps5_bo_wait_for_idle;
 struct radv_physical_device pdev={.info={1000000}};struct radv_device dev={&ws.base,&pdev};
 struct u_trace_context ctx={&dev};struct radeon_winsys_bo bo={.va=0x1000};uint64_t values[3]={7,11,UINT64_MAX};
 struct radv_utrace_timestamps_bo trace={&bo,values};struct ac_cmdbuf cs={.untouched=99};
 radv_ps5_cs_add_buffer(&cs,&bo);CHECK(cs.untouched==99);
 CHECK(radv_utrace_read_timestamp(&ctx,&trace,0,0,NULL)==7 && target==100 && wait_calls==1);
 CHECK(radv_utrace_read_timestamp(&ctx,&trace,8,0,NULL)==11 && wait_calls==1);
 CHECK(radv_utrace_read_timestamp(&ctx,&trace,16,0,NULL)==U_TRACE_NO_TIMESTAMP && wait_calls==1);
 wait_success=false;CHECK(radv_utrace_read_timestamp(&ctx,&trace,0,0,NULL)==7 && wait_calls==2);
 printf("{\"actual_consumer_cases\":5,\"first_offset_waits\":2,\"global_wait_target\":100,\"cs_add_buffer_records\":0}\n");return 0;
}
'''


def main(args):
    model = check_model()
    optimized = subprocess.run([sys.executable, '-B', '-O', str(Path(__file__).resolve()), '--model-only'],
                               capture_output=True, text=True, timeout=60)
    require(optimized.returncode == 0 and json.loads(optimized.stdout) == model,
            'Attribution checks differ under Python -O: ' + optimized.stderr)
    rel = 'src/amd/vulkan/layers/radv_utrace_layer.c'
    trace, trace_notice = pinned(args.mesa_source, rel)
    bo_rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_bo.c'
    cs_rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_cs.c'
    bo, notice = composed(args.composed_source, bo_rel)
    cs, cs_notice = composed(args.composed_source, cs_rel)
    body = function(bo, 'radv_ps5_bo_wait_for_idle') + function(cs, 'radv_ps5_cs_add_buffer')
    body += function(trace, 'radv_utrace_read_timestamp')
    run(args, 'm03-last-use', notice + '\n' + cs_notice + '\n' + trace_notice + '\n' + PREFIX + body + MAIN,
        {'consumer': args.mesa_source / rel, 'bo': args.composed_source / bo_rel,
         'cs': args.composed_source / cs_rel, 'model': ROOT / 'driver/mesa/pc_last_use.py'},
        {'attribution_model_normal_and_optimized': model,
         'remaining': 'Production lacks complete descriptor/BDA/secondary use capture; keep global fallback and runtime unchanged'})


if __name__ == '__main__':
    if sys.argv[1:] == ['--model-only']:
        print(json.dumps(check_model()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ['mesa-source', 'composed-source', 'clang', 'out']:
            parser.add_argument('--' + name, type=Path, required=True)
        main(parser.parse_args())
