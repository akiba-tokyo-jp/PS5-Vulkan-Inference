#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Analyze the fixed 15-block four-profile manual series offline."""
import argparse
import hashlib
import json
from pathlib import Path

from analyze_tails import BASE, compare, parse

ORDERS = ['ABDC', 'BCAD', 'CDBA', 'DACB']
PROFILES = {'B': 'fma', 'C': 'licm', 'D': 'cumulative'}


def block_prefix_overrides(parser, entries):
    """Select declared technical-interruption replacements, never by effect size."""
    selected = {}
    for entry in entries:
        number, separator, prefix = entry.partition('=')
        if (not separator or not number.isdecimal() or not 1 <= int(number) <= 15
                or not prefix or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in prefix)
                or int(number) in selected):
            parser.error('--block-prefix-override requires a unique block 1..15 and a simple prefix: BLOCK=PREFIX')
        selected[int(number)] = prefix
    return selected


def case_prefix_overrides(parser, entries):
    """Replace an unmeasured slot while preserving its original failed attempt."""
    selected = {}
    for entry in entries:
        slot, separator, prefix = entry.partition('=')
        number, hyphen, letter = slot.partition('-')
        if (not separator or not hyphen or not number.isdecimal()
                or not 1 <= int(number) <= 15 or letter not in ('a', 'b', 'c', 'd')):
            parser.error('--case-prefix-override requires BLOCK-LETTER=PREFIX, for example 12-b=reval-block-v2r')
        key = f'{int(number)}-{letter}'
        if key in selected:
            parser.error('Duplicate --case-prefix-override slot')
        selected[key] = block_prefix_overrides(parser, [f'{number}={prefix}'])[int(number)]
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-root', type=Path, required=True)
    parser.add_argument('--out-dir', type=Path, required=True)
    parser.add_argument('--case-prefix', default='reval-block')
    parser.add_argument('--block-prefix-override', action='append', default=[], metavar='BLOCK=PREFIX')
    parser.add_argument('--case-prefix-override', action='append', default=[], metavar='BLOCK-LETTER=PREFIX')
    args = parser.parse_args()
    overrides = block_prefix_overrides(parser, args.block_prefix_override)
    case_overrides = case_prefix_overrides(parser, args.case_prefix_override)
    prior = BASE.parent / 'docs/experiments/hardware-source-integration-results.json'
    prior_bytes = prior.read_bytes()
    previous = json.loads(prior_bytes)
    values = {profile: [] for profile in 'ABCD'}
    launch_orders = []
    for index in range(15):
        order = ORDERS[index % len(ORDERS)]
        launch_orders.append(order)
        for profile in order:
            prefix = case_overrides.get(f'{index + 1}-{profile.lower()}', overrides.get(index + 1, args.case_prefix))
            label = f'{prefix}-{index + 1:02}-{profile.lower()}'
            cycle = args.evidence_root / label
            receipt = json.loads((cycle / 'close-minimal/complete.private.json').read_text())
            assert receipt['normal_OS_close_accepted'] and receipt['native_eboot_count'] == 0
            values[profile].append(parse(cycle / 'startup-minimal/probe.private.log'))
    args.out_dir.mkdir(parents=True, exist_ok=False)
    for letter, name in PROFILES.items():
        focus = set(previous['inconclusive_generic_noninferiority_metrics'][name])
        assert len(focus) == {'fma': 13, 'licm': 7, 'cumulative': 6}[name]
        orders = ['AB' if order.index('A') < order.index(letter) else 'BA' for order in launch_orders]
        result = compare(values['A'], values[letter], focus, orders=orders)
        result.update(
            series='predeclared_four_profile_blocks',
            launch_order_blocks=launch_orders,
            control_profile='correctness_only',
            candidate_profile=name,
            candidate_block_letter=letter,
            case_prefix=args.case_prefix,
            block_prefix_overrides=overrides,
            case_prefix_overrides=case_overrides,
            focus_record_sha256=hashlib.sha256(prior_bytes).hexdigest(),
            simultaneous_comparison_scope='42 generic metrics within this control/profile contrast',
            across_three_contrasts_familywise_adjustment=False,
        )
        with (args.out_dir / f'{name}.json').open('x') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write('\n')
        print(json.dumps(dict(
            profile=name,
            unresolved_predeclared_metrics=[row['metric'] for row in result['metrics']
                if row['predeclared_followup_metric'] and not row['simultaneous_noninferior_within_5_percent']],
            regressions=[row['metric'] for row in result['metrics']
                if row['all_42_simultaneous_regression_above_5_percent']],
            CI=False,
        )))


if __name__ == '__main__':
    main()
