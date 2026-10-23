#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Expand actual NIR memory modes and dynamic vectorization with the pinned AMD legality callback."""
import argparse
from pathlib import Path
from host_nir import compile_and_run, source_function, pinned_text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    text = pinned_text(source, 'src/amd/common/nir/ac_nir.c')
    callbacks = source_function(text, 'align_load_store_size') + source_function(text, 'ac_nir_mem_vectorize_callback')
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/memory_modes.c').read_text(encoding='utf-8'),
        {'callbacks.h': callbacks}, includes=[source / 'src/amd', source / 'src/amd/common', source / 'src/amd/common/nir'])
    print(result.decode().strip())


if __name__ == '__main__':
    main()
