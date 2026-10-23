#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce optional compiler patches from pinned source and reviewable snippets."""
import argparse
import difflib
from pathlib import Path
import subprocess

from build_checks import require
from build_idle_marker import PIN

HERE = Path(__file__).resolve().parent
REL = 'src/amd/vulkan/radv_shader.c'


def original(source):
    return subprocess.run(['git', '-C', str(source), 'show', PIN + ':' + REL],
                          check=True, capture_output=True).stdout.decode('utf-8')


def make_vector(source):
    before = original(source)
    snippet = (HERE / 'half_vector_transform.c').read_text(encoding='utf-8')
    marker = 'void\nradv_optimize_nir_algebraic_late(nir_shader *nir)'
    require(before.count(marker) == 1, 'Pinned compiler insertion point changed')
    guard = '#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT)\n'
    after = before.replace(marker, guard + snippet + '#endif\n\n' + marker)
    start = after.index(marker)
    end = after.index('\n}\n', start)
    invocation = '''
#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT)
   if (nir->info.stage == MESA_SHADER_COMPUTE && nir->options->support_16bit_alu) {
      NIR_PASS(_, nir, nir_shader_instructions_pass, radv_nir_select_half_vector_before_f32,
               nir_metadata_control_flow, NULL);
      NIR_PASS(_, nir, nir_opt_dce);
   }
#endif'''
    after = after[:end] + invocation + after[end:]
    return before, after


def make_combined(source, bounded):
    before = original(source)
    marker = 'void\nradv_optimize_nir_algebraic_late(nir_shader *nir)'
    vector = (HERE / 'half_vector_transform.c').read_text(encoding='utf-8')
    if bounded:
        licm = (HERE / 'bounded_licm_transform.c').read_text(encoding='utf-8')
        licm_define, licm_function = 'BOUNDED_LICM', 'radv_nir_bounded_licm_filter'
    else:
        patch = (HERE / 'patches/0001-ps5-hoist-loop-invariant-addressing.patch').read_text(encoding='utf-8')
        added = '\n'.join(line[1:] for line in patch.splitlines() if line.startswith('+') and not line.startswith('+++'))
        licm = added[added.index('/* Descriptor'):added.index('\n#endif')] + '\n'
        licm_define, licm_function = 'LATE_LICM', 'radv_nir_late_licm_filter'
    definitions = '#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT)\n' + vector + '#endif\n\n'
    definitions += '#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_' + licm_define + ')\n' + licm + '#endif\n\n'
    after = before.replace(marker, definitions + marker)
    start = after.index(marker)
    end = after.index('\n}\n', start)
    invocation = '''
#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT)
   if (nir->info.stage == MESA_SHADER_COMPUTE && nir->options->support_16bit_alu) {
      NIR_PASS(_, nir, nir_shader_instructions_pass, radv_nir_select_half_vector_before_f32,
               nir_metadata_control_flow, NULL);
      NIR_PASS(_, nir, nir_opt_dce);
   }
#endif
#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_''' + licm_define + ''')
   if (nir->info.stage == MESA_SHADER_COMPUTE) {
      NIR_PASS(_, nir, nir_opt_licm, ''' + licm_function + ''');
      NIR_PASS(_, nir, nir_opt_dce);
   }
#endif'''
    return before, after[:end] + invocation + after[end:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mesa-source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--kind', choices=['vector', 'bounded-licm', 'vector-bounded', 'vector-licm'], default='vector')
    args = p.parse_args()
    before, after = make_vector(args.mesa_source)
    if args.kind == 'bounded-licm':
        before = original(args.mesa_source)
        snippet = (HERE / 'bounded_licm_transform.c').read_text(encoding='utf-8')
        marker = 'void\nradv_optimize_nir_algebraic_late(nir_shader *nir)'
        guard = '#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_BOUNDED_LICM)\n'
        after = before.replace(marker, guard + snippet + '#endif\n\n' + marker)
        start = after.index(marker)
        end = after.index('\n}\n', start)
        invocation = '''
#if defined(__PROSPERO__) && defined(RADV_PS5_EXPERIMENT_BOUNDED_LICM)
   if (nir->info.stage == MESA_SHADER_COMPUTE) {
      NIR_PASS(_, nir, nir_opt_licm, radv_nir_bounded_licm_filter);
      NIR_PASS(_, nir, nir_opt_dce);
   }
#endif'''
        after = after[:end] + invocation + after[end:]
    if args.kind in {'vector-bounded', 'vector-licm'}:
        before, after = make_combined(args.mesa_source, args.kind == 'vector-bounded')
    diff = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                      fromfile='a/' + REL, tofile='b/' + REL))
    prefix = '''From: PS5 Vulkan Inference downstream
Subject: [PATCH] radv: fold vector half selects with composed source swizzles

Optional compute-only vector extension of the existing scalar H1 experiment.
Retain conversion controls, one-use conversion guard and F32 arithmetic.
No new hardware capability or default activation. Mesa-derived change: MIT.
Persistent shader/pipeline caches remain disabled until separately qualified.

'''
    if args.kind == 'bounded-licm':
        prefix = '''From: PS5 Vulkan Inference downstream
Subject: [PATCH] radv: bound optional late LICM to scalar addressing costs

Alternative to the measured H3 profile; preserve its independent control.
Speculate only cheap scalar integer ALU and conservative read-only scalar
memory. Mesa can-reorder checks still exclude volatile memory. No new hardware
capability or default activation. Mesa-derived change: MIT. Caches stay disabled.

'''
    if args.kind in {'vector-bounded', 'vector-licm'}:
        prefix = '''From: PS5 Vulkan Inference downstream
Subject: [PATCH] radv: compose optional vector half folding with explicit LICM control

Reproducible composition of reviewed mechanisms over the exact Mesa pin.
The selected LICM is either existing H3 or the independent bounded alternative;
never run both and claim the bounded alternative limits H3. Vector folding
retains the scalar H1 contract. No default or capability change. MIT.
Persistent caches remain disabled; runtime qualification is separate.

'''
    args.out.write_text(prefix + diff, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
