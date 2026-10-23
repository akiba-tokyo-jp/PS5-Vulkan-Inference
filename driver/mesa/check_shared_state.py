#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual actual shared-state setup tests; all native entry points are CPU stubs."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require

PREFIX=r'''/* Extracted function: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"state fixture failed: %s at %d\n",#x,__LINE__);exit(1); } } while(0)
#define OS_TIMEOUT_INFINITE UINT64_MAX
#define VK_SUCCESS 0
#define VK_ERROR_DEVICE_LOST (-4)
#define G_03093C_OFFCHIP_GRANULARITY_GFX103(p) ((p)&15)
#define G_03093C_OFFCHIP_BUFFERING_GFX103(p) (((p)>>4)&255)
typedef int VkResult;
enum radv_ps5_fault_reason { RADV_PS5_FAULT_PLATFORM=1,RADV_PS5_FAULT_WAIT=2 };
struct radv_ps5_queue { uint64_t tess_factor_ring_va,submitted_seq;uint32_t tess_factor_ring_size;bool hs_offchip_param_set;int fault_reason; };
struct radv_ps5_winsys { struct {uint32_t hs_offchip_param;} info; };
struct radv_ps5_ctx { uint64_t tess_factor_ring_va;uint32_t tess_factor_ring_size;struct radv_ps5_winsys *ws; };
static unsigned waits,tf_calls,hs_calls;
static bool wait_ok;
static int tf_result,hs_result;
static struct radv_ps5_ctx *active;
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) { return q->fault_reason!=0; }
static void radv_ps5_queue_fail(struct radv_ps5_queue *q,enum radv_ps5_fault_reason reason) { if(!q->fault_reason)q->fault_reason=reason; }
static bool radv_ps5_queue_wait_seq(struct radv_ps5_queue *q,uint64_t seq,uint64_t timeout) {
 CHECK(seq==q->submitted_seq&&timeout==OS_TIMEOUT_INFINITE);waits++;return wait_ok;
}
static int radv_ps5_set_tess_factor_ring(uint64_t va,uint32_t size) {
 CHECK(va==active->tess_factor_ring_va&&size==active->tess_factor_ring_size);tf_calls++;return tf_result;
}
static int radv_ps5_set_hs_offchip_param(uint32_t granularity,uint32_t buffering) {
 CHECK(granularity==(active->ws->info.hs_offchip_param&15));
 CHECK(buffering==((active->ws->info.hs_offchip_param>>4)&255));hs_calls++;return hs_result;
}
static void reset(struct radv_ps5_queue *q,struct radv_ps5_ctx *ctx,struct radv_ps5_winsys *ws) {
 *q=(struct radv_ps5_queue){.tess_factor_ring_va=16,.tess_factor_ring_size=128,.submitted_seq=9};
 *ctx=(struct radv_ps5_ctx){.tess_factor_ring_va=256,.tess_factor_ring_size=64,.ws=ws};
 ws->info.hs_offchip_param=0x421;active=ctx;waits=tf_calls=hs_calls=0;wait_ok=true;tf_result=hs_result=0;
}
'''
MAIN=r'''
int main(void) {
 struct radv_ps5_queue q;struct radv_ps5_ctx ctx;struct radv_ps5_winsys ws;
 reset(&q,&ctx,&ws);ctx.tess_factor_ring_va=0;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_SUCCESS&&!waits&&!tf_calls&&!hs_calls);
 reset(&q,&ctx,&ws);CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_SUCCESS);
 CHECK(waits==1&&tf_calls==1&&hs_calls==1&&q.hs_offchip_param_set&&q.tess_factor_ring_va==256&&q.tess_factor_ring_size==64);
 waits=tf_calls=hs_calls=0;CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_SUCCESS&&!waits&&!tf_calls&&!hs_calls);
 reset(&q,&ctx,&ws);q.hs_offchip_param_set=true;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_SUCCESS&&waits==1&&tf_calls==1&&!hs_calls);
 reset(&q,&ctx,&ws);wait_ok=false;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_ERROR_DEVICE_LOST);
 CHECK(q.fault_reason==RADV_PS5_FAULT_WAIT&&!tf_calls&&!hs_calls&&q.tess_factor_ring_va==16&&!q.hs_offchip_param_set);
 reset(&q,&ctx,&ws);tf_result=7;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_ERROR_DEVICE_LOST);
 CHECK(q.fault_reason==RADV_PS5_FAULT_PLATFORM&&tf_calls==1&&!hs_calls&&q.tess_factor_ring_va==16&&!q.hs_offchip_param_set);
 reset(&q,&ctx,&ws);hs_result=9;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_ERROR_DEVICE_LOST);
 CHECK(q.fault_reason==RADV_PS5_FAULT_PLATFORM&&q.tess_factor_ring_va==256&&!q.hs_offchip_param_set);
 waits=tf_calls=hs_calls=0;CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_ERROR_DEVICE_LOST&&!waits&&!tf_calls&&!hs_calls);
 reset(&q,&ctx,&ws);q.tess_factor_ring_va=ctx.tess_factor_ring_va;q.tess_factor_ring_size=ctx.tess_factor_ring_size;
 CHECK(radv_ps5_configure_shared_state(&ctx,&q)==VK_SUCCESS&&!waits&&!tf_calls&&hs_calls==1&&q.hs_offchip_param_set);
 puts("{\"actual_shared_state_cases\":9,\"failed_setup_not_published\":true,\"GPU_calls\":0}");
 return 0;
}
'''


def main(args):
    text=args.patched_source.read_text()
    start=text.index('static VkResult\nradv_ps5_configure_shared_state(')
    begin=text.index('{',start)
    at,depth=begin+1,1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'state.c').write_text(PREFIX+text[start:at]+MAIN)
    compile=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(out/'state.c'),
                            '-o',str(out/'state.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-3500:])
    run=subprocess.run([str(out/'state.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-3500:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['patched-source','clang','out']:
        p.add_argument('--'+name,type=Path,required=True)
    main(p.parse_args())
