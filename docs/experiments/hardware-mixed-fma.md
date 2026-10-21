# FP16 selection before FP32 conversion experiment

This is shared RADV/NIR compiler work in the unofficial downstream derivative
of PS5_Vulkan. The pinned Mesa source is
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. Application shaders and precision
policy are unchanged between compiler arms.

The first standalone console inventory exposed two half-to-single conversions
followed by a 32-bit conditional select for each dynamically selected packed
half input. The candidate selects the original half bits before a single
conversion. It requires scalar destinations, two single-use F16-to-F32
conversions, and identical per-instruction floating-point controls. It copies
those controls to the replacement conversion and preserves the shader execution
modes. F32 accumulation and all PS5 dot/scratch restrictions remain unchanged.

The patch is compute-only and disabled unless compiled with
`RADV_PS5_EXPERIMENT_FP16_SELECT=1` for the native target. Host checks compile
the actual patched function against the existing host NIR library, test six
positive/negative/idempotence shapes and 131,072 exact selected IEEE half
widenings. These checks are not native exceptional-value or model qualification.

Use the common `hardware_optimization` fixture and diagnostic ISA patch on both
arms. Disable persistent shader caches on both arms to avoid reusing code from
the unchanged source pin. Before any production/cache-enabled adoption, assign
a new driver build/cache identity. A binary rebuilt with this experimental
single-member method is not a cache-compatible release.

The initial inventory passed 6,889,480 full scalar comparisons and confirmed
Wave32/64 from pipeline executable properties. Its synthetic performance differs
by matrix size, so no global Wave32 default is justified. This is one launch,
not repeated compiler A/B acceptance. The original MOSS SELF and service were
restored after inventory. Updated A/B results belong in the result record;
no speedup or adoption is claimed by this preparation document.

Required next gates are identical final shader inputs, actual ISA and resource
comparison, independent alternating native launches, exceptional-value coverage,
unchanged MOSS/LLM regressions, and the predeclared quality/tail thresholds.
The previous LLM CPU-reference failure remains a failed gate. Keep this patch
separate from application-specific kernel changes and from default implementation.
CI and GitHub Actions are prohibited.
