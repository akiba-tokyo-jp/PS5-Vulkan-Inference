# FP16 selection before FP32 conversion experiment

Branch: `experiment/hw-mixed-fma`. This is shared RADV/NIR compiler work in
the unofficial downstream derivative of PS5_Vulkan. Mesa pin:
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. Identical application shaders,
precision, allocator and queue policy are retained between compiler arms.

The minimal inventory exposed duplicated half-to-single conversions followed
by a 32-bit select for dynamically chosen packed-half inputs. The candidate
selects the original half bits before one conversion. It requires scalar
destinations, two single-use F16-to-F32 conversions, and identical conversion
floating-point controls. It copies those controls and preserves shader
execution modes. F32 accumulation and all PS5 dot/scratch restrictions remain
unchanged. The patch is native compute-only and disabled without
`RADV_PS5_EXPERIMENT_FP16_SELECT=1`.

The actual patched NIR function passed six structural/control/exclusion cases
and 131,072 selected-half widenings on the host. Five independent alternating
native A/B pairs passed 68,894,800 fully checked matrix scalars and existing
copy/fence/concurrent regressions. An added native diagnostic passed 1,048,576
mixed-FMA results per arm, including half subnormals, signed zero, infinities
and NaN classification under the unchanged shader's default modes. This does
not cover all operand combinations or every explicit float-control mode.

Actual captured ACO code uses `v_fma_mix_f32`: the mixed-input matrix removes
four F16-to-F32 conversions and shrinks from 348 to 336 bytes. Across local
sizes 64/128/256 and waves 32/64 at 256x256, paired GPU time drops 10.80-14.23%.
The synthetic-nibble fixture improves 4.33-8.96%; it is not a real GGML Q4_0
kernel. Smaller shapes have weaker effects. No increased allocated VGPR/LDS/
scratch/spill usage was observed. Resource estimates are not physical occupancy.

The small LLM's 7,392,000 GPU A/B scalars match exactly, but both arms retain
the pre-existing CPU-reference NRMSE failure: 1.159915% versus the 1% limit.
The patch is integrated as selectable shared-driver source. Activation is
explicit; full-client quality and tail acceptance remain separate. Whole-application timing,
selected evidence, remaining gates and original-service restoration are
recorded in the [qualification report](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/docs/experiments/hardware-compiler-qualification.md).

For manual reproduction, use `driver/mesa/build_members.py` with the exact Mesa
checkout/compile database, LLVM ar, the common snapshot-fixed/ISA-query control
archive, a fresh `--out`, this branch's
`0001-ps5-select-half-before-f32-conversion.patch`, and
`--define RADV_PS5_EXPERIMENT_FP16_SELECT=1`. Only `radv_shader.c.o` may change
relative to that control. `check_fp16_select.py` compiles the actual extracted
transform against a supplied pinned host NIR build; it does not run a build
graph or CI. The common native fixture is in `benchmarks/hardware_optimization`.
Use its build/analyze/compare helpers with separate launches and frozen inputs.

Disable persistent caches on both experimental arms. A cache-enabled production
release needs a distinct verified driver/compiler build/cache identity. Keep
application-specific allocator/physical-device/platform objects when relinking
MOSS; replacing the entire generic archive is invalid. Preserve the original
SELF/configuration and restore it via normal OS closure. Keep this individual
comparison separate from other factors. The owner-requested composition with
LICM has its own `experiment/hw-combined` branch and matched controls; its
results do not replace this individual record. Retain both options for future
LLM patterns and qualify each client before rollout. CI and GitHub Actions
remain prohibited.
