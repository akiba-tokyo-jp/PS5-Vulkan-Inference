#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize supplied PS5 qualification logs offline. Never launches any test."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics


def records(text, prefix):
    return [dict(re.findall(r'(\w+)=([^ ]+)', line))
            for line in text.splitlines() if line.startswith(prefix+' ')]


def distribution(values):
    values = sorted(values)
    assert values and all(math.isfinite(x) and x > 0 for x in values)
    return dict(n=len(values), median=statistics.median(values),
                p95=values[math.ceil(len(values)*.95)-1],
                minimum=values[0], maximum=values[-1])


def parse(path):
    text = path.read_text(encoding='utf-8')
    assert 'code=vulkan-qualification-v3 ' in text
    assert text.splitlines()[-1] == 'END status=passed failures=0'
    assert not any(s.startswith('FAIL ') for s in text.splitlines())
    samples, copies, gemms = [records(text, s) for s in ('SAMPLE', 'COPY', 'GEMM')]
    assert len(samples) == 111 and len(copies) == 28 and len(gemms) == 21
    assert all(int(s['mismatches']) == 0 for s in samples+copies+gemms)
    fences = records(text, 'FENCE_POLL')
    assert len(fences) == 37 and all(s['result'] == '0' and s['queries'] == '10000' for s in fences)
    timeouts = records(text, 'TIMEOUT')
    assert len(timeouts) == 4 and all(s['result'] == '2' for s in timeouts)
    stress = records(text, 'STRESS')
    assert len(stress) == 2 and {s['queue'] for s in stress} == {'0', '1'}
    assert all(s['pending'] == s['error'] == '0' and int(s['submissions']) > 0 for s in stress)
    assert 'FRAGMENTATION allocated=24 holes=12 reallocated=12 retained=0 status=passed ' in text
    cases = {}
    for c in range(3):
        warm = [s for s in samples if s['phase'] == 'warm' and int(s['case']) == c]
        assert len(warm) == 31
        cases[str(c)] = {key: distribution([int(s[field]) for s in warm])
                         for key, field in [('wall_ns', 'wall_ns'), ('gpu_ns', 'gpu_ns')]}
    out = dict(status='passed',
               dispatch=cases,
               fence_poll_per_call_equivalent_ns=distribution(
                   [int(s['wall_ns'])/10000 for s in fences if s['phase'] == 'warm']),
               copies={}, reference_gemm={},
               timeout_checks=[{k: int(v) for k, v in s.items()} for s in timeouts],
               stress=[{k: int(v) for k, v in s.items()} for s in stress],
               timestamp_outside_CPU_envelope=text.count('TIMESTAMP_UNTRUSTED'),
               fragment_allocations=24, fragment_holes_refilled=12,
               numeric_mismatches=0)
    for count in (1, 16, 128, 512):
        warm = [s for s in copies if s['phase'] == 'warm' and int(s['copies']) == count]
        assert len(warm) == 5
        out['copies'][str(count)] = {key: distribution([int(s[key]) for s in warm]) for key in ('wall_ns', 'gpu_ns')}
        out['copies'][str(count)]['payload_bytes'] = 64*1024*1024*count
        out['copies'][str(count)]['zero_timeout_results'] = sorted(set(int(s['zero_timeout_result']) for s in warm))
    for mode in range(3):
        warm = [s for s in gemms if s['phase'] == 'warm' and int(s['mode']) == mode]
        assert len(warm) == 5
        out['reference_gemm'][str(mode)] = {key: distribution([int(s[key]) for s in warm]) for key in ('wall_ns', 'gpu_ns')}
        out['reference_gemm'][str(mode)]['operations'] = 2*256**3
    config, = records(text, 'QUALIFICATION_BEGIN')
    out['stress_requested_seconds'] = int(config['stress_seconds'])
    out['submissions'] = 111+28+21+sum(s['submissions'] for s in out['stress'])
    # Preserve every heap: zero host-heap usage does not mean that the separate
    # device heap is unused. Budget/free extent and live usage are different.
    out['budget_snapshots'] = [{k: int(v) for k, v in re.findall(r'(heap|budget_bytes|usage_bytes)=(\d+)', line)}
                               for line in text.splitlines() if ' budget_bytes=' in line]
    return out


def compare(a, b, metric):
    control = [metric(x) for x in a]
    candidate = [metric(x) for x in b]
    return dict(control_launch_medians=control, candidate_launch_medians=candidate,
                control_median=statistics.median(control), candidate_median=statistics.median(candidate),
                paired_change_percent=[100*(y/x-1) for x, y in zip(control, candidate)],
                median_change_percent=100*(statistics.median(candidate)/statistics.median(control)-1))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--control', type=Path, action='append', required=True)
    p.add_argument('--candidate', type=Path, action='append', required=True)
    p.add_argument('--pair-order', choices=['AB', 'BA'], action='append', required=True)
    p.add_argument('--control-soak', type=Path)
    p.add_argument('--candidate-soak', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    assert len(args.control) == len(args.candidate) >= 5
    assert len(args.pair_order) == len(args.control)
    assert len({x.resolve() for x in args.control+args.candidate}) == len(args.control+args.candidate)
    assert len({hashlib.sha256(x.read_bytes()).digest() for x in args.control+args.candidate}) == len(args.control+args.candidate)
    a, b = [list(map(parse, paths)) for paths in (args.control, args.candidate)]
    summary = dict(schema='ps5-vulkan-driver-qualification-v1',
                   independent_launch_pairs=len(a), pair_orders=args.pair_order,
                   historical_uncorrected_results_pooled=False,
                   fence_poll_ns=compare(a, b, lambda x: x['fence_poll_per_call_equivalent_ns']['median']),
                   dispatch={}, control=a, candidate=b,
                   inference_speedup_inferred=False, hardware_peak_inferred=False,
                   external_timestamp_calibration=False, CI=False)
    for c in range(3):
        summary['dispatch'][str(c)] = {
            key: compare(a, b, lambda x: x['dispatch'][str(c)]['wall_ns'][key]) for key in ('median', 'p95')}
    summary['reference_gemm'] = {
        str(mode): {key: compare(a, b, lambda x: x['reference_gemm'][str(mode)][key]['median'])
                    for key in ('wall_ns', 'gpu_ns')}
        for mode in range(3)}
    summary['copy'] = {
        str(count): {key: compare(a, b, lambda x: x['copies'][str(count)][key]['median'])
                     for key in ('wall_ns', 'gpu_ns')}
        for count in (1, 16, 128, 512)}
    summary['long_copy_timestamp_CPU_slope_ratio'] = {
        arm: [(r['copies']['512']['gpu_ns']['median']-r['copies']['128']['gpu_ns']['median']) /
              (r['copies']['512']['wall_ns']['median']-r['copies']['128']['wall_ns']['median']) for r in runs]
        for arm, runs in [('control', a), ('candidate', b)]}
    if args.control_soak or args.candidate_soak:
        assert args.control_soak and args.candidate_soak
        summary['soak'] = {arm: parse(path) for arm, path in [('control', args.control_soak), ('candidate', args.candidate_soak)]}
        assert all(x['stress_requested_seconds'] == 1800 for x in summary['soak'].values())
        assert all(all(s['elapsed_ns'] >= 1800*10**9 for s in x['stress']) for x in summary['soak'].values())
    with args.out.open('x', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({k: summary[k] for k in ('independent_launch_pairs', 'fence_poll_ns', 'dispatch')}, indent=2))


if __name__ == '__main__':
    main()
