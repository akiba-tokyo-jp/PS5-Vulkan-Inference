#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise actual NIR divergence and pinned AMD scalar-memory flagging."""
import argparse
from pathlib import Path
from host_nir import compile_and_run, source_function


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    text = (source / 'src/amd/common/nir/ac_nir_lower_mem_access_bit_sizes.c').read_text(encoding='utf-8')
    first = text.index('typedef struct {')
    declarations = text[first:text.index('typedef struct {', first + 1)]
    callbacks = declarations + source_function(text, 'set_smem_access_flags') + source_function(text, 'ac_nir_flag_smem_for_loads')
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/uniform_memory.c').read_text(encoding='utf-8'),
        {'callbacks.h': callbacks}, includes=[source / 'src/amd', source / 'src/amd/common', source / 'src/amd/common/nir'])
    print(result.decode().strip())
