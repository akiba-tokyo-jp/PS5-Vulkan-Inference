# V03: independent driver corpus

Status: 13 fixture inputs and CPU references prepared; five GLSL shaders compiled
and validated as Vulkan 1.2 SPIR-V on the PC. The standalone Vulkan runner passes
`clang -std=c11 -O2 -Wall -Wextra -Werror -fsyntax-only` against the pinned public
Vulkan headers. No GPU driver was loaded or GPU program executed.
The same runner also compiles to a PS5-target ELF object on the PC with the
pinned native compiler command and `-Werror`; it is not linked into a native title.

The versioned corpus covers odd/small/medium/large FP32 GEMM, FP16 storage with
F32 accumulation, synthetic packed Q4 matrix-vector operations, LDS reduction
with a partial workgroup, and contiguous/strided memory access. Synthetic Q4 is
explicitly not a production GGML Q4_0 layout. Inputs use bounded dyadic values;
their products/sums fit exact F32 for this corpus. Integer references include
modular overflow. Four independent host-reference methods pass normally and
under `python -O`.

`prepare_corpus.py` writes private binary fixtures, complete-output references,
SPIR-V and hashed manifests into a fresh local directory. The C runner accepts
one shader and fixture at a time, uses three storage buffers and a 16-byte push
constant block, and compares the complete readback exactly. It creates no
persistent pipeline cache. Use it only with the disabled shader-persistence
profile and a verified native adapter. The runner has no console connection or
deployment code. It has not been linked into or run as a PS5 title.

The runner retains all resources on ambiguous submit/wait and relies on ordinary
OS title close; it does not destroy in-flight allocations. It emits in-stream
GPU timestamp ticks, valid bits, period and CPU submit/wait time. Modular
subtraction is bounded by the CPU interval; zero, out-of-budget and ambiguous
wrap intervals are rejected. The timed batch includes repeated dispatches and
their required write-order barriers, so it is not a pure arithmetic instruction
latency. Calibrated-clock observers remain separate.

The future native protocol requires 15 independent balanced launch pairs,
minimum one-second measured batches, matched artifacts/settings, separate cold
and warm runs, full readbacks and predeclared simultaneous/tail intervals. The
JSON also lists required synchronization/allocation companion fixtures; compute
coverage does not substitute for those independent driver checks. Historical
failed LLM CPU-reference gates and inconclusive tails remain unchanged.

Rollback retains the immutable current-profile artifacts. Source/CPU/IR checks
do not establish console speed or native quality acceptance. Console execution,
deployment and CI are prohibited for the current task.
