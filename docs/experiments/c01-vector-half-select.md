# C01: vector half selection before F32 conversion

Control: existing `mixed-fma` scalar H1 profile at downstream `87aa9c6`.
Candidate: explicit `vector-fma` profile and
`RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT=1`, against Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. This optional profile is independent
of H3 and does not replace the existing measured profiles.

The old rule rejects conversion vectors. The new rule composes each select
source swizzle with its conversion input swizzle, selects the original half
channels, and emits one identically controlled F32 conversion. Both conversion
results must still have one use, their FP controls must agree, and both inputs
must be 16-bit. F32 accumulation, target identity and hardware exclusions remain
unchanged. The reviewable snippet reproduces the patch with
`make_compiler_patch.py`.

Manual CPU-only validation on 2026-10-23:

- Actual linked NIR transformations passed 30 structural cases across widths
  1, 2, 3, 4, 8 and 16, including swizzles, strict controls, incompatible controls,
  shared conversion users and a non-half negative control.
- An evaluator of the actual replacement NIR graph matched 340 selected channel
  values. Inputs include NaNs, infinities, signed zero, normal and denormal half
  encodings. The host half ABI also passed all 131,072 encoding/condition cases.
- Replacement conversion controls are preserved and the pass is idempotent.
- The patched `radv_shader.c` cross-compiles for the existing PS5 target.

Reproduce with `check_fp16_vector_select.py --host-build <configured-host-build>
--out <fresh-directory>` and `check_shader_patch.py` with the new patch/define.
Private fixture outputs are `.local/c01-vector-nir` and `.local/c01-cross`.

This establishes a legal graph rewrite and source compilation. The host half
ABI is not a PS5 floating-point implementation. ISA/register impact, compile
cost in complete pipelines, native numeric behavior and performance are not
qualified. No GPU was loaded, no console contacted, no application relinked,
and no CI run. Persistent shader/pipeline caches remain disabled. Roll back by
selecting `mixed-fma` or `control`; the candidate is default off.
