#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise actual scalar/vector half-select NIR with a bit-pattern oracle."""
import argparse
from pathlib import Path
from host_nir import compile_and_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    source = (here / 'corpus/half_vector.c').read_text(encoding='utf-8')
    result = compile_and_run(args.host_build, args.out, source,
                            {'transform.h': (here / 'half_vector_transform.c').read_text(encoding='utf-8')})
    print(result.decode('utf-8').strip())


if __name__ == '__main__':
    main()
