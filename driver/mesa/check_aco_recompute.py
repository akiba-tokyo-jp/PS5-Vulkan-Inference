#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run maintained pure-host ACO resource/scheduling/encoding fixtures."""
import argparse
import json
from pathlib import Path
from host_nir import compile_and_run, pinned_text
from prepare_recompute_patch import NAME, render
from build_checks import require


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'native-build', 'aco-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--broader-pressure-control', action='store_true', help='Rejected diagnostic-only 128-VGPR cost control')
    p.add_argument('--constraint-loss-control', action='store_true', help='Rejected historical operand replacement; must fail annotated-use checks')
    args = p.parse_args()
    source = args.mesa_source.resolve()
    native = args.native_build.resolve()
    pinned_text(source, 'src/amd/compiler/aco_spill.cpp')
    patch = Path(__file__).parent / 'patches' / NAME
    require(patch.read_text() == render(source), 'Runtime patch and CPU candidate source differ')
    fixture = (Path(__file__).parent / 'corpus/aco_recompute.cpp').read_text()
    candidate = (Path(__file__).parent / 'corpus/bounded_recompute.h').read_text()
    if args.constraint_loss_control:
        candidate = candidate.replace('o.setTemp(tmp);', 'o = Operand(tmp);')
        candidate = candidate.replace('if (o.isFixed() || o.isPrecolored() || o.isVectorAligned()) return 0;', '')
    if args.broader_pressure_control:
        candidate = candidate.replace('<= p->dev.vgpr_limit', '<= 128')
        fixture = fixture.replace('pressure <= 192', 'pressure <= 64')
    includes = [source / 'src/amd', source / 'src/amd/compiler', source / 'src/amd/common',
                source / 'src/amd/common/nir', native / 'src/amd/compiler', native / 'src/amd/common', native / 'src/amd']
    result = compile_and_run(args.host_build, args.out,
        fixture, {'bounded_recompute.h': candidate},
        extra_objects=sorted(path for path in args.aco_build.resolve().glob('*.obj')
            if not path.stem.startswith(('aco_isel_', 'aco_select_')) and
            path.stem not in {'aco_interface', 'ac_gpu_info'}), cpp=True, includes=includes + [Path(__file__).parent / 'corpus'])
    rows = [json.loads(line) for line in result.decode().splitlines() if line.strip()]
    controls = {(r['wave'], r['pressure'], r['shape']): r for r in rows if r['variant'] == 0}
    candidates = [r for r in rows if r['variant']]
    pairs = [(controls[(r['wave'], r['pressure'], r['shape'])], r) for r in candidates]
    summary = dict(actual_aco_arms=len(rows), pre_post_cpu_graph_comparisons=len(rows) * 256,
        candidate_comparisons=len(pairs), changed_arms=sum(r['changed_values'] > 0 for r in candidates),
        smaller_encoding_pairs=sum(b['code_bytes'] < a['code_bytes'] for a,b in pairs),
        larger_encoding_pairs=sum(b['code_bytes'] > a['code_bytes'] for a,b in pairs),
        fewer_spilled_vgpr_pairs=sum(b['spilled_vgprs'] < a['spilled_vgprs'] for a,b in pairs),
        constrained_use_arms=sum(r['shape'] >= 9 for r in rows),
        constrained_rewrites=sum(r['constrained_rewrites'] for r in rows),
        diagnostic_broader_pressure_control=args.broader_pressure_control, native_execution=False)
    (args.out / 'results.json').write_text(json.dumps(dict(summary=summary, records=rows), indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
