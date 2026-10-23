#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run maintained pure-host ACO dependency/memory/control-flow scheduling fixtures."""
import argparse
import json
from pathlib import Path
from host_nir import compile_and_run, pinned_text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'native-build', 'aco-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    native = args.native_build.resolve()
    pinned_text(source, 'src/amd/compiler/aco_scheduler.cpp')
    includes = [source / 'src/amd', source / 'src/amd/compiler', source / 'src/amd/common',
                source / 'src/amd/common/nir', native / 'src/amd/compiler', native / 'src/amd/common', native / 'src/amd']
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/aco_dependencies.cpp').read_text(encoding='utf-8'),
        extra_objects=sorted(path for path in args.aco_build.resolve().glob('*.obj')
            if not path.stem.startswith(('aco_isel_', 'aco_select_')) and
            path.stem not in {'aco_interface', 'ac_gpu_info'}), cpp=True, includes=includes)
    rows = [json.loads(line) for line in result.decode().splitlines() if line.strip()]
    pairs = [(a, b) for a, b in zip(rows[::2], rows[1::2])]
    summary = dict(actual_aco_arms=len(rows), scheduler_pairs=len(pairs),
                   smaller_encoded_pairs=sum(b['code_bytes'] < a['code_bytes'] for a, b in pairs),
                   fewer_wait_pairs=sum(b['waitcnt'] < a['waitcnt'] for a, b in pairs),
                   all_cpu_graph_oracles_equal=all(r['oracle_equivalent'] for r in rows),
                   native_execution=False)
    (args.out / 'results.json').write_text(json.dumps(dict(summary=summary, records=rows), indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
