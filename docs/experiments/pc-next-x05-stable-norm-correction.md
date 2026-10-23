# X05 mandatory correction: Stable numerical norms

Control: `pc-next/platform-offline-coverage` (`020273c`). Independent review
found that squaring raw binary64 values underflowed for reference `[1e-200]`
and candidate `[0]`, falsely producing zero NRMSE. The earlier seven-test
record is preserved; it did not cover that input and is insufficient without
this correction.

Norms now scale each vector before squaring and combine mantissa/exponent
ratios without overflowing intermediate energies. Opposite finite extreme
values use half-differences plus an explicit exponent. Zero-reference policy
and nonfinite-input rejection remain explicit.

Eight tests pass in normal and optimized Python. Regression cases include the
smallest positive subnormal, 1e-300, 1e-200, 1e200, 1e308, opposite-sign 1e308,
huge/tiny ratios, zero error, and GPU A/B agreement that cannot override a CPU
failure. This follow-up is required for X05 admission. No GPU, PS5, application,
network, persistent-cache activation, or CI was used.
