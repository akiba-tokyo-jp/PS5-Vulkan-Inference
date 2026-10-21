#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Analyze existing 15-block matrix/ISA captures offline; never access a GPU."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import statistics

from analyze_tails import t_quantile
from analyze_profile_blocks import ORDERS, PROFILES, block_prefix_overrides, case_prefix_overrides

spec = importlib.util.spec_from_file_location('hardware_observation',
    Path(__file__).resolve().parent.parent / 'hardware_optimization/analyze.py')
hardware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hardware)


def compare_matrix(control, candidate, orders):
    assert len(control) == len(candidate) == len(orders) == 15
    assert len({run['log_sha256'] for run in control + candidate}) == 30
    assert all(run['dispatches_per_timing_sample'] == 256 for run in control + candidate)
    ordinary = t_quantile(.975, 14)
    simultaneous = t_quantile(1 - .05 / 48, 14)
    result = []
    for index, first in enumerate(control[0]['cases']):
        if first['mode'] == 'half_encoding_numeric':
            continue
        other = candidate[0]['cases'][index]
        for field in ['id', 'mode', 'local', 'requested_wave', 'actual_wave']:
            assert first[field] == other[field]
        for runs, initial in [(control, first), (candidate, other)]:
            assert all(run['cases'][index]['machine_code_sha256'] == initial['machine_code_sha256']
                       and run['cases'][index]['statistics'] == initial['statistics'] for run in runs)
        for shape in ['128', '256']:
            samples = []
            for runs in [control, candidate]:
                assert all(run['cases'][index]['warm'][shape]['samples'] == 5 for run in runs)
                samples.append([run['cases'][index]['warm'][shape]['GPU_ns_per_dispatch_median'] for run in runs])
            a, b = samples
            logs = [math.log(y / x) for x, y in zip(a, b)]
            mean = statistics.mean(logs)
            se = statistics.stdev(logs) / math.sqrt(15)
            def interval(critical):
                return [100 * math.expm1(mean - critical * se), 100 * math.expm1(mean + critical * se)]
            family = interval(simultaneous)
            result.append(dict(mode=first['mode'], local=first['local'], wave=first['actual_wave'], n=int(shape),
                control_GPU_ns_per_dispatch_by_launch=a, candidate_GPU_ns_per_dispatch_by_launch=b,
                paired_geometric_change_percent=100 * math.expm1(mean), ordinary_95_percent_CI=interval(ordinary),
                simultaneous_24_matrix_95_percent_CI=family, noninferior_within_5_percent=family[1] <= 5,
                regression_above_5_percent=family[0] > 5,
                control_code_sha256=first['machine_code_sha256'], candidate_code_sha256=other['machine_code_sha256'],
                control_statistics=first['statistics'], candidate_statistics=other['statistics']))
    assert len(result) == 24
    return dict(schema='ps5-current-matrix-block-comparison-v1', independent_pairs=15, orders=orders,
                warm_samples_per_shape_per_launch=5, dispatches_per_timing_sample=256,
                confidence_scope='24 matrix timing metrics within this profile contrast; not a joint 66-metric or three-contrast guarantee',
                all_matrix_output_checks_passed=True, actual_wave_sizes_verified=True,
                ISA_and_resources_identical_within_each_arm=True,
                verified_matrix_scalars=sum(run['verified_output_scalars'] for run in control + candidate),
                additional_half_encoding_scalars=sum(run['half_encoding_verified_scalars'] for run in control + candidate),
                quantized_fixture='Synthetic fixed-scale nibbles; not production GGML quantization',
                input_log_sha256=[run['log_sha256'] for run in control + candidate],
                profile_activation_unchanged=True, rows=result, CI=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-root', type=Path, required=True)
    parser.add_argument('--llvm-mc', type=Path, required=True)
    parser.add_argument('--private-out', type=Path, required=True)
    parser.add_argument('--out-dir', type=Path, required=True)
    parser.add_argument('--case-prefix', default='reval-block')
    parser.add_argument('--block-prefix-override', action='append', default=[], metavar='BLOCK=PREFIX')
    parser.add_argument('--case-prefix-override', action='append', default=[], metavar='BLOCK-LETTER=PREFIX')
    args = parser.parse_args()
    overrides = block_prefix_overrides(parser, args.block_prefix_override)
    case_overrides = case_prefix_overrides(parser, args.case_prefix_override)
    values = {letter: [] for letter in 'ABCD'}
    args.private_out.mkdir(parents=True, exist_ok=False)
    orders = [ORDERS[index % 4] for index in range(15)]
    for index, order in enumerate(orders, 1):
        for letter in order:
            prefix = case_overrides.get(f'{index}-{letter.lower()}', overrides.get(index, args.case_prefix))
            label = f'{prefix}-{index:02}-{letter.lower()}'
            folder = args.evidence_root / label
            closed = json.loads((folder / 'close-minimal/complete.private.json').read_text())
            assert closed['normal_OS_close_accepted'] and closed['native_eboot_count'] == 0
            values[letter].append(hardware.analyze(folder / 'startup-minimal/probe.private.log',
                                                 args.llvm_mc, args.private_out / label))
    args.out_dir.mkdir(parents=True, exist_ok=False)
    for letter, name in PROFILES.items():
        paired_orders = ['AB' if order.index('A') < order.index(letter) else 'BA' for order in orders]
        result = compare_matrix(values['A'], values[letter], paired_orders)
        result.update(candidate_profile=name, launch_order_blocks=orders, case_prefix=args.case_prefix,
                      block_prefix_overrides=overrides, case_prefix_overrides=case_overrides)
        with (args.out_dir / f'{name}.json').open('x') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write('\n')
        print(json.dumps(dict(profile=name, matrix_metrics=len(result['rows']),
            unresolved=sum(not row['noninferior_within_5_percent'] for row in result['rows']),
            regressions=sum(row['regression_above_5_percent'] for row in result['rows']), CI=False)))


if __name__ == '__main__':
    main()
