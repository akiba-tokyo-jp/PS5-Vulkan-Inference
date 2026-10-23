# X05: Shared corpus and quality contract

Control: `pc-next/x04-owned-io-model` (`1674fe8`). Driver-only validation now
checks the real 13-case independent corpus for FP32, half-input/FP32 GEMM,
synthetic Q4, LDS reduction, and strided memory coverage. Missing categories,
duplicate identities, escaped shader paths, cache enablement, and overriding
historical quality failures are rejected. Driver selectors admit hardware,
capability, compiler, precision, and shape criteria; model-specific selectors
and client fields fail closed. No application code is changed.

Seven tests pass in normal and optimized Python. They include a composed signed
nibble decode, matrix-vector calculation, and reduction with independently
expanded integer reference sums; zero-reference and nonfinite cases; and
exact GPU A/B agreement that still fails the CPU quality gate. The historical
1.159915% NRMSE versus 1% limit remains a failed historical fixture, not a new
application measurement. Existing corpus limits remain max_abs <= 0.0001 and
NRMSE <= 0.00001. Run `python -B driver/mesa/test_pc_quality_contract.py`.

This provides shared compiler/corpus admission boundaries for image generation
and LLM clients. Attention/GEMM fusion, KV layout, model residency, and client
graph changes remain client-owned; none is silently moved into this driver.
Native arithmetic/performance and application quality still require their own
authorized comparisons. No GPU execution, PS5, application edit/relink,
network, persistent cache, or CI was used.
