#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the actual queue-poll functions into a small manual host harness.

Models GPU marker visibility at flush and a new submit after the submitted
snapshot. It is not a substitute for multithreaded/console stress testing.
"""
import argparse
from pathlib import Path
import subprocess

HARNESS = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
struct radv_ps5_queue { uint64_t submitted_seq, completed_seq; volatile uint32_t *marker; };
static struct radv_ps5_queue *active;
static unsigned flushes, advance_after_snapshot;
static uint64_t read_atomic(uint64_t *p) {
    uint64_t value = *p;
    if (p == &active->submitted_seq && advance_after_snapshot) {
        active->submitted_seq++; advance_after_snapshot = 0;
    }
    return value;
}
#define p_atomic_read(p) read_atomic(p)
static uint64_t p_atomic_cmpxchg(uint64_t *p, uint64_t old, uint64_t value) {
    uint64_t observed = *p; if (observed == old) *p = value; return observed;
}
static void radv_ps5_cpu_flush(const void *p, size_t bytes) { (void)p; assert(bytes==4); flushes++; }
@FUNCTION@
int main(void) {
    volatile uint32_t marker = 0;
    struct radv_ps5_queue queue = {0, 0, &marker}; active = &queue;
    assert(radv_ps5_queue_poll(&queue) == 0);
    assert(flushes == @IDLE_FLUSHES@);
    queue.submitted_seq = 1;
    assert(radv_ps5_queue_poll(&queue) == 0);
    marker = 1;
    assert(radv_ps5_queue_poll(&queue) == 1 && queue.completed_seq == 1);
    unsigned before = flushes;
    for (unsigned i=0; i<10000; i++) assert(radv_ps5_queue_poll(&queue) == 1);
    assert(flushes-before == @IDLE_FLUSHES@*10000);
    advance_after_snapshot = 1;
    assert(radv_ps5_queue_poll(&queue) == 1 && queue.submitted_seq == 2);
    assert(queue.completed_seq == 1); /* A concurrent new submit stays pending. */
    assert(radv_ps5_queue_poll(&queue) == 1);
    marker = 2; assert(radv_ps5_queue_poll(&queue) == 2);
    queue.submitted_seq = (UINT64_C(1)<<32)+3;
    queue.completed_seq = (UINT64_C(1)<<32)-1;
    marker = 1; assert(radv_ps5_queue_poll(&queue) == (UINT64_C(1)<<32)+1);
    marker = 3; assert(radv_ps5_queue_poll(&queue) == queue.submitted_seq);
    puts("queue poll: idle, pending, completion, concurrent-new-submit and 32-bit wrap passed");
    return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('control-source', 'candidate-source', 'clang', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert not out.exists()
    out.mkdir(parents=True)
    for name, path, idle_flushes in [('control', args.control_source, 1),
                                     ('candidate', args.candidate_source, 0)]:
        text = path.read_text(encoding='utf-8')
        start = text.index('uint64_t\nradv_ps5_queue_poll(')
        end = text.index('\n/* A marker', start)
        function = text[start:end].strip()
        assert function.endswith('}') and function.count('radv_ps5_queue_poll') == 1
        source = out/(name+'.c')
        source.write_text(HARNESS.replace('@FUNCTION@', function).replace('@IDLE_FLUSHES@', str(idle_flushes)), encoding='utf-8')
        executable = out/(name+'.exe')
        subprocess.run([str(args.clang), '-std=c11', '-Wall', '-Wextra', '-Werror',
                        str(source), '-o', str(executable)], check=True)
        subprocess.run([str(executable)], check=True)


if __name__ == '__main__':
    main()
