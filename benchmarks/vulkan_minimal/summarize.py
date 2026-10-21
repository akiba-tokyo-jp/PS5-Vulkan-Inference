#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate a complete supplied probe log and emit a shareable timing summary.

Offline only. Does not execute a benchmark or establish timestamp accuracy.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics


def summarize(raw, provenance):
    lines = raw.decode('utf-8').splitlines()
    assert lines[-1] == 'END status=passed failures=0', 'incomplete/failed probe'
    assert sum(x.startswith('BEGIN ') for x in lines) == 1, 'mixed runs'
    assert not any(x.startswith(('FAIL', 'mismatch ')) for x in lines), 'failed check'
    begin = next(x for x in lines if x.startswith('BEGIN '))
    build = re.search(r'\bbuild=([A-Za-z0-9-]+)\b', begin).group(1)
    rows = [dict(re.findall(r'(\w+)=([^ ]+)', x)) for x in lines if x.startswith('SAMPLE ')]
    assert len(rows) == 111, 'expected all 111 samples'
    cases = []
    for case in range(3):
        samples = [r for r in rows if int(r['case']) == case]
        assert len(samples) == 37 and [int(r['index']) for r in samples] == list(range(37)), 'sample order/count'
        for index, row in enumerate(samples):
            assert row['phase'] == ('warmup' if index < 6 else 'warm'), 'phase mismatch'
            assert int(row['words']) == (1048576 if case == 2 else 4096), 'workload mismatch'
            assert int(row['dispatches']) == (32 if case == 1 else 1), 'dispatch mismatch'
            assert int(row['mismatches']) == 0, 'incorrect result'
            assert int(row['wall_ns']) == int(row['submit_ns']) + int(row['wait_ns']), 'invalid CPU interval'
            assert int(row['wall_ns']) > 0, 'invalid clock'
            if int(row['timestamp_available']):
                assert 0 < int(row['gpu_ns']) <= int(row['wall_ns']), 'timestamp outside CPU envelope'
        warm = samples[6:]
        stats = {}
        for field in ('submit_ns', 'wait_ns', 'wall_ns', 'thread_cpu_ns', 'gpu_ns'):
            values = sorted(int(r[field]) for r in warm)
            stats[field] = dict(median=statistics.median(values), min=values[0],
                                p95=values[math.ceil(.95 * len(values))-1], max=values[-1])
        cases.append(dict(case=case, warmup=6, samples=31, timings=stats))
    def source_hash(name):
        matches = {r['sha256'] for r in provenance['hashes'] if Path(r['path']).name == name}
        assert len(matches) == 1, 'missing/ambiguous input: ' + name
        return matches.pop()
    archives = {r['sha256'] for r in provenance['hashes']
                if Path(r['path']).name.startswith('libvulkan_radeon') and r['path'].endswith('.a')}
    assert len(archives) == 1, 'ambiguous driver archive'
    return dict(schema='ps5-vulkan-minimal-summary-v1', build=build,
                log_sha256=hashlib.sha256(raw).hexdigest(),
                benchmark_source_sha256=source_hash('main.c'), shader_sha256=source_hash('probe.comp'),
                driver_archive_sha256=archives.pop(), cases=cases, exact_integer_readback=True,
                inference_measured=False, GPU_timestamp_accuracy_verified=False,
                CPU_logging_inside_interval=False, samples_independent_processes=False)


def compare(control, candidate):
    for key in ('schema', 'benchmark_source_sha256', 'shader_sha256'):
        assert control[key] == candidate[key], 'different benchmark inputs'
    assert control['driver_archive_sha256'] != candidate['driver_archive_sha256'], 'same driver'
    changes = []
    for a, b in zip(control['cases'], candidate['cases']):
        assert a['case'] == b['case'] and a['samples'] == b['samples'] == 31
        changes.append(dict(case=a['case'], **{
            metric + '_median_change_percent': 100 * (b['timings'][metric]['median'] /
                                                     a['timings'][metric]['median'] - 1)
            for metric in ('submit_ns', 'wall_ns', 'gpu_ns')
            if a['timings'][metric]['median'] > 0}))
    return dict(comparison='exploratory_single_process_per_arm', changes=changes,
                driver_adopted=False, inference_speedup_proven=False,
                next_gate='independent launches with reversed order, then MOSS/LLM regressions')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--provenance', type=Path, required=True)
    parser.add_argument('--control', type=Path)
    args = parser.parse_args()
    result = summarize(args.log.read_bytes(), json.loads(args.provenance.read_text(encoding='utf-8')))
    if args.control:
        result['comparison'] = compare(json.loads(args.control.read_text(encoding='utf-8')), result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
