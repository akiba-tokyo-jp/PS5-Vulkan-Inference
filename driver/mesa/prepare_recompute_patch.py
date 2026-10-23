#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Render the opt-in ACO candidate from the exact header used by CPU checks."""
import argparse
import difflib
from pathlib import Path
from host_nir import pinned_text
from build_checks import require

NAME = 'pc-c09-bounded-recompute.patch'
REL = 'src/amd/compiler/aco_interface.cpp'
HEADER_REL = 'src/amd/compiler/aco_ps5_bounded_recompute.h'


def render(source):
    original = pinned_text(source, REL)
    include = '''#if defined(RADV_PS5_EXPERIMENT_RECOMPUTE_TWO_USES) && !defined(RADV_PS5_EXPERIMENT_BOUNDED_RECOMPUTE)
#error "Two-use recomputation requires bounded recomputation"
#endif
#if defined(RADV_PS5_EXPERIMENT_BOUNDED_RECOMPUTE)
#if RADV_PS5_EXPERIMENT_BOUNDED_RECOMPUTE != 1
#error "The bounded recomputation switch must be 1"
#endif
#if defined(RADV_PS5_EXPERIMENT_RECOMPUTE_TWO_USES) && RADV_PS5_EXPERIMENT_RECOMPUTE_TWO_USES != 1
#error "The two-use recomputation switch must be 1"
#endif
#include "aco_ps5_bounded_recompute.h"
#endif
'''
    modified = original.replace('#include "aco_ir.h"\n', '#include "aco_ir.h"\n\n' + include, 1)
    needle = '   live_var_analysis(program.get());\n'
    require(modified.count(needle) == 1, 'Unexpected pinned pre-spill hook')
    modified = modified.replace(needle, needle + '''#if defined(RADV_PS5_EXPERIMENT_BOUNDED_RECOMPUTE)
#if defined(RADV_PS5_EXPERIMENT_RECOMPUTE_TWO_USES)
   const bool recompute_two_uses = true;
#else
   const bool recompute_two_uses = false;
#endif
   if (!options->optimisations_disabled &&
       ps5_bounded_recompute(program.get(), recompute_two_uses)) {
      validate(program.get());
      live_var_analysis(program.get());
   }
#endif
''', 1)
    header = (Path(__file__).parent / 'corpus/bounded_recompute.h').read_text()
    patch = ''.join(difflib.unified_diff(original.splitlines(True), modified.splitlines(True),
                                      fromfile='a/' + REL, tofile='b/' + REL))
    patch += ''.join(difflib.unified_diff([], header.splitlines(True),
                                       fromfile='/dev/null', tofile='b/' + HEADER_REL))
    return patch


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mesa-source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(render(args.mesa_source), encoding='utf-8', newline='\n')
