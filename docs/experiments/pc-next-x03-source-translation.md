# X03: Bounded source translation to the Vulkan shader interface

Control: `pc-next/x02-code-object-structure` (`9d3ff82`). An owned MIT source
fixture implements a strict elementwise subset with CUDA-like index syntax.
The translator accepts only that exact signature and bounds guard, scalar
`a`, `x[i]`, `y[i]`, constants, and at most 16 additions/subtractions/products.
It emits GLSL for the existing corpus interface: three storage buffers and a
16-byte push constant block. Explicit `precise` intermediates preserve the
contraction policy. No third-party CUDA source or runtime code is copied.

Three kernels (2, 2, and 4 arithmetic operations) were translated, compiled to
Vulkan 1.2 SPIR-V, validated, and inspected for `NoContraction` decorations and
the bounds branch. For each, 1,025 outputs from the original source under a
host thread-index harness and from the translated scalar expression matched
an independent FP32 tree reference byte-for-byte. Padded indices were included.
Three unit tests additionally reject division, calls, warp/barrier operations,
neighbor accesses, changed bounds/signature, and excessive input. All passed
in normal and optimized Python. Private evidence: `.local/x03pc3` and
`.local/x03pc4`; earlier harness failures remain private staging.

Run the manual `check_pc_kernel_translation.py` with explicit host Clang,
glslc, spirv-val, spirv-dis, and a fresh output path. This is source porting,
not CUDA binary compatibility or an implemented CUDA/HIP runtime. Shared
memory, synchronization, atomics, divergent control flow, types beyond FP32,
library calls, and runtime allocation are outside the grammar and fail closed.
These engineering bounds make a narrow kernel port reviewable; they do not
support estimating a general compatibility-layer project or native speedup.

GPU numerical/performance admission remains pending. No GPU execution, PS5,
application edit/relink, network, persistent cache, or CI was used. Keep a
direct Vulkan source implementation as the rollback path; expand the grammar
only for a concrete reuse case with independent numerical tests.
