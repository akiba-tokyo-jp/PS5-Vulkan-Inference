# Late invariant addressing experiment

This independent shared RADV/NIR experiment addresses repeated indexing and
read-only scalar loads observed after descriptor lowering. It does not change
GGML weight blocks, predecode policy, application shaders, accumulation types,
or advertised GPU instructions. Mesa pin:
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`.

The common compiler already performs LICM before descriptor lowering. The
candidate revisits loop-invariant code after late algebraic lowering, using
Mesa's existing LICM machinery with a conservative filter. Pure ALU may move.
Read-only scalar memory also needs the existing can-reorder check and either
dominance of loop exit or Mesa's explicit `ACCESS_CAN_SPECULATE` permission.
Volatile, writable, non-scalar-memory, and unsupported speculative loads remain
excluded. No barrier, memory scope, or descriptor capability is weakened.

The experiment is native compute-only and default off unless compiled with
`RADV_PS5_EXPERIMENT_LATE_LICM=1`. Actual host NIR checks verify movement of pure
ALU and explicitly permitted speculation, retention of non-dominating loads,
volatile/writable exclusion, and idempotence. Compilation and host checks do
not establish native speed or application correctness.

Use identical shaders, fixed control, disabled persistent caches, and separate
native launches. Inspect loop-body ISA, register/scratch growth, complete output,
and GPU timing before application tests. The synthetic nibble fixture is a
generic extraction/addressing test, not a real GGML Q4_0 implementation.
Reject the candidate for resource pressure, unchanged/noise-level performance,
numerical failures, or tail regressions. Assign a new build/cache identity
before any cache-enabled production release. No adoption is claimed here.
CI and GitHub Actions remain prohibited.
