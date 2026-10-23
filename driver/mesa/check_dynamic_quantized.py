#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run maintained pure-host ACO dynamic quantized NIR-to-ACO fixtures."""
import argparse
import json
from pathlib import Path
from host_nir import compile_and_run, pinned_text, source_function


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'native-build', 'aco-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    native = args.native_build.resolve()
    common = pinned_text(source, 'src/amd/common/nir/ac_nir.c')
    callbacks = source_function(common, 'ac_nir_op_supports_packed_math_16bit')
    callbacks += source_function(common, 'ac_nir_lower_phis_to_scalar_cb')
    includes = [source / 'src/amd', source / 'src/amd/compiler', source / 'src/amd/common',
                source / 'src/amd/common/nir', native / 'src/amd/compiler', native / 'src/amd/common', native / 'src/amd']
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/dynamic_quantized.cpp').read_text(encoding='utf-8'), {'callbacks.h': callbacks},
        extra_objects=sorted(path for path in args.aco_build.resolve().glob('*.obj')
            if path.stem not in {'aco_interface', 'ac_gpu_info'}), cpp=True, includes=includes)
    rows = [json.loads(line) for line in result.decode().splitlines() if line.strip()]
    (args.out / 'results.json').write_text(json.dumps(dict(summary=rows[-1], records=rows[:-1]), indent=2) + '\n')
    print(json.dumps(rows[-1]))


if __name__ == '__main__':
    main()
