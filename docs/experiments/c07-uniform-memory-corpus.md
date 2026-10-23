# C07: retain uniform-address and scalar-memory proof

Disposition: no new scalar-selection rule justified. The existing AMD pass
reruns NIR divergence analysis and requires reorderable/read-only memory before
marking scalar loads. Uniform address alone is insufficient for mutable or
volatile data. A blanket scalarization would remove a necessary memory proof.

On 2026-10-23 actual linked NIR divergence plus the verbatim pinned AMD flagging
pass passed seven cases: uniform read-only global and coherent read-only global
loads select SMEM; divergent addresses, mutable loads, volatile loads, atomic
64-bit SSBO loads and the LLVM global-load control do not. The fixture records
that a uniform mutable result can remain nondivergent while correctly staying
off SMEM. This distinction is intentional and is not repaired by forcing a flag.

Reproduce: `check_uniform_memory.py --mesa-source <pin> --host-build
<configured-host-build> --out <fresh-directory>`. Accepted private output:
`.local/c07-uniform-final`. The earlier overly broad fixture expectation about
mutable-result divergence is retained privately; the final assertion checks
memory legality separately from address divergence.

This is NIR/selection metadata evidence, not physical cache-order testing,
register allocation or native correctness/performance qualification. Existing
lowering remains the control. No new patch/profile/default, console access,
native execution, application relink or CI; caches remain disabled.
