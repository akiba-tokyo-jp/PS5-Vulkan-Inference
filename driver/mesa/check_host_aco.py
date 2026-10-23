#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run maintained pure-host ACO resource/scheduling/encoding fixtures."""
import argparse
from pathlib import Path
from host_nir import compile_and_run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'native-build', 'aco-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    native = args.native_build.resolve()
    includes = [source / 'src/amd', source / 'src/amd/compiler', source / 'src/amd/common',
                source / 'src/amd/common/nir', native / 'src/amd/compiler', native / 'src/amd/common', native / 'src/amd']
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/aco_resources.cpp').read_text(encoding='utf-8'),
        extra_objects=sorted(path for path in args.aco_build.resolve().glob('*.obj')
            if not path.stem.startswith(('aco_isel_', 'aco_select_')) and
            path.stem not in {'aco_interface', 'ac_gpu_info'}), cpp=True, includes=includes)
    print(result.decode('utf-8').strip())


if __name__ == '__main__':
    main()
