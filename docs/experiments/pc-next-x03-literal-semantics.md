# X03 follow-up: Source literal semantics

Control: `pc-next/q11-bounded-dependency-coverage` (`d543459`). The bounded
translator now rejects unsuffixed C floating literals, whose double promotion
would differ from FP32 GLSL, and integer-only arithmetic subtrees, whose source
overflow semantics are outside this port. Only exactly representable bounded
integer literals combined with floating operands are admitted. This narrows
the grammar rather than silently changing arithmetic.

Four unit tests pass in normal and optimized Python. Four kernels, including
the added integer-literal case, pass actual host compile/link/execute comparison
for 1,025 outputs each against an independent FP32 tree, plus actual SPIR-V
compilation, validation, bounds-branch and contraction-policy inspection.
Private outputs: `.local/x03pc5` and `.local/x03pc6`. No GPU/PS5 execution,
CUDA runtime/binary compatibility, network, application change, or CI is claimed.
