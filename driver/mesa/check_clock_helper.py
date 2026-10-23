#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise actual clock-helper ownership and errors with PC CPU stubs."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require

PREFIX = r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define RADV_PS5_CLOCK_WORDS_OFFSET 1024
#define RADV_PS5_CLOCK_VALUE_OFFSET 2048
#define PKT3(a,b,c) 0
#define PKT3_RELEASE_MEM 0
#define EVENT_TYPE(a) 0
#define EVENT_INDEX(a) 0
#define EOP_DATA_SEL(a) 0
#define V_028A90_BOTTOM_OF_PIPE_TS 0
#define EOP_DATA_SEL_TIMESTAMP 0
#define CHECK(x) do { if(!(x)){fprintf(stderr,"clock fixture failed at %d\n",__LINE__);exit(1);} } while(0)
enum radv_ps5_fault_reason { RADV_PS5_FAULT_WAIT=1, RADV_PS5_FAULT_SUBMIT=2 };
struct radv_ps5_queue { int fault_reason,submit_lock;struct {uint8_t *cpu;} marker_memory; };
static _Alignas(8) uint8_t page[4096];
static struct radv_ps5_queue queue;
static unsigned submissions;
static bool native_gpu=true, no_queue=false;
static int submit_error;
static bool never_complete;
static uint64_t now,increment;
static uint64_t os_time_get_nano(void) { uint64_t value=now;now+=increment;return value; }
static bool radv_ps5_platform_runs_gpu(void) {return native_gpu;}
static struct radv_ps5_queue *radv_ps5_queue_get(void) {return no_queue?NULL:&queue;}
static bool radv_ps5_queue_is_lost(struct radv_ps5_queue *q) {return q->fault_reason!=0;}
static void radv_ps5_queue_fail(struct radv_ps5_queue *q,enum radv_ps5_fault_reason reason) {if(!q->fault_reason)q->fault_reason=reason;}
static void simple_mtx_lock(int *lock) {(void)lock;}
static void simple_mtx_unlock(int *lock) {(void)lock;}
static void radv_ps5_cpu_flush(const void *p,size_t size) {(void)p;(void)size;}
static int radv_ps5_submit(uint32_t *words,uint32_t count,volatile uint32_t *marker,uint32_t value) {
 (void)words;(void)marker;(void)value;CHECK(count==8);submissions++;
 if(!submit_error&&!never_complete) *(uint64_t *)(page+RADV_PS5_CLOCK_VALUE_OFFSET)=0;
 return submit_error;
}
static void reset(void) {
 memset(page,0,sizeof(page));queue=(struct radv_ps5_queue){.marker_memory={page}};
 submissions=0;native_gpu=true;no_queue=false;submit_error=0;never_complete=false;now=100;increment=UINT64_C(250000000);
}
'''
MAIN = r'''
int main(void) {
 uint64_t output=77;
 reset();native_gpu=false;CHECK(radv_ps5_read_gpu_clock()==10&&!submissions);
 reset();CHECK(radv_ps5_winsys_get_timestamp(&output)&&output==0&&submissions==1&&!queue.fault_reason);
 reset();no_queue=true;CHECK(!radv_ps5_winsys_get_timestamp(&output)&&!submissions);
 reset();queue.fault_reason=1;CHECK(radv_ps5_read_gpu_clock()==0&&!submissions);
 reset();submit_error=7;CHECK(!radv_ps5_winsys_get_timestamp(&output)&&queue.fault_reason==RADV_PS5_FAULT_SUBMIT&&submissions==1);
 reset();never_complete=true;output=77;CHECK(!radv_ps5_winsys_get_timestamp(&output)&&output==77&&queue.fault_reason==RADV_PS5_FAULT_WAIT);
 *(uint64_t *)(page+RADV_PS5_CLOCK_VALUE_OFFSET)=123;
 CHECK(radv_ps5_read_gpu_clock()==0&&submissions==1&&*(uint64_t *)(page+RADV_PS5_CLOCK_VALUE_OFFSET)==123);
 reset();never_complete=true;now=UINT64_MAX-UINT64_C(900000000);increment=UINT64_C(100000000);
 CHECK(!radv_ps5_winsys_get_timestamp(&output)&&queue.fault_reason==RADV_PS5_FAULT_WAIT);
 puts("{\"actual_clock_cases\":8,\"valid_zero_preserved\":true,\"ambiguous_storage_not_reused\":true,\"GPU_calls\":0}");
 return 0;
}
'''


def function(text, name):
    start = text.index('\n' + name + '(')
    start = text.rfind('\n', 0, start - 1) + 1
    opening = text.index('{', start)
    at, depth = opening + 1, 1
    while depth:
        depth += (text[at] == '{') - (text[at] == '}')
        at += 1
    return text[start:at] + '\n'


def main(args):
    require(not args.out.exists(), 'Use a fresh output directory')
    args.out.mkdir(parents=True)
    cs = args.cs_source.read_text()
    winsys = args.winsys_source.read_text()
    fixture = args.out / 'clock.c'
    fixture.write_text(PREFIX + function(cs, 'radv_ps5_read_gpu_clock') +
                       function(winsys, 'radv_ps5_winsys_get_timestamp') + MAIN)
    executable = args.out / 'clock.exe'
    compilation = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                                  str(fixture), '-o', str(executable)], capture_output=True)
    require(compilation.returncode == 0, compilation.stderr.decode(errors='replace'))
    execution = subprocess.run([str(executable)], capture_output=True)
    require(execution.returncode == 0, execution.stderr.decode(errors='replace'))
    result = json.loads(execution.stdout)
    result.update(console_execution=False, CI=False)
    (args.out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['cs-source', 'winsys-source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
