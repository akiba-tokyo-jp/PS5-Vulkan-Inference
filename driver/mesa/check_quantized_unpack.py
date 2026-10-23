#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only actual NIR unpack/conversion arithmetic and algebraic checks."""
import argparse
from pathlib import Path
from host_nir import compile_and_run


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host-build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/quantized_unpack.c').read_text(encoding='utf-8'))
    print(result.decode().strip())
