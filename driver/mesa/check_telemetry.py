#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile actual submit telemetry in both modes using PC-only CPU stubs."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require

PREFIX = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
static unsigned clock_calls, time_calls;
#ifdef RADV_PS5_EXPERIMENT_TELEMETRY
static uint64_t os_time_get_nano(void) { clock_calls++; return UINT64_C(11000000000)*clock_calls; }
static void radv_ps5_submit_times(uint64_t times[3]) { time_calls++;times[0]=11;times[1]=22;times[2]=33; }
#endif
'''
MAIN = r'''
int main(void) {
 uint64_t start=RADV_PS5_OBSERVER_NOW();
 radv_ps5_note_submission(16,start,start);
 radv_ps5_note_submission(32,start,start);
#ifdef RADV_PS5_EXPERIMENT_TELEMETRY
 if(clock_calls!=3 || time_calls!=1) return 1;
#else
 if(clock_calls || time_calls) return 1;
#endif
 return 0;
}
'''


def main(args):
    require(not args.out.exists(), 'Use a fresh output directory')
    args.out.mkdir(parents=True)
    source = args.patched_source.read_text()
    start = source.index('/* Opt-in diagnostics;')
    end = source.index('/* The process submit lock', start)
    fixture = args.out / 'telemetry.c'
    fixture.write_text(PREFIX + source[start:end] + MAIN)
    results = {}
    for enabled in [False, True]:
        executable = args.out / ('enabled.exe' if enabled else 'disabled.exe')
        command = [str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                   str(fixture), '-o', str(executable)]
        if enabled:
            command.append('-DRADV_PS5_EXPERIMENT_TELEMETRY=1')
        compilation = subprocess.run(command, capture_output=True)
        require(compilation.returncode == 0, compilation.stderr.decode(errors='replace'))
        run = subprocess.run([str(executable)], capture_output=True)
        require(run.returncode == 0, 'Telemetry CPU fixture failed')
        if enabled:
            value = json.loads(run.stderr)
            require(value['submissions'] == 2 and value['command_words'] == 48 and
                    value['gpu_busy_percent'] is None and value['memory_bandwidth_bytes_per_s'] is None,
                    'Invalid structured telemetry')
        else:
            require(not run.stderr and not run.stdout, 'Disabled telemetry emitted output')
        results['enabled' if enabled else 'disabled'] = 'passed'
    results.update(actual_source_extracted=True, disabled_observer_clock_calls=0, console_execution=False, CI=False)
    (args.out / 'result.private.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['patched-source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
