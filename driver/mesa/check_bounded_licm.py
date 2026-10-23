#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare actual H3 and bounded LICM movement with the linked host NIR."""
import argparse
from pathlib import Path
from host_nir import compile_and_run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host-build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    here = Path(__file__).resolve().parent
    patch = (here / 'patches/0001-ps5-hoist-loop-invariant-addressing.patch').read_text(encoding='utf-8')
    added = '\n'.join(line[1:] for line in patch.splitlines() if line.startswith('+') and not line.startswith('+++'))
    original = added[added.index('static bool\nradv_nir_late_licm_filter'):added.index('\n#endif')]
    headers = {'transform.h': original + '\n' + (here / 'bounded_licm_transform.c').read_text(encoding='utf-8')}
    result = compile_and_run(args.host_build, args.out,
                            (here / 'corpus/bounded_licm.c').read_text(encoding='utf-8'), headers)
    print(result.decode('utf-8').strip())


if __name__ == '__main__':
    main()
