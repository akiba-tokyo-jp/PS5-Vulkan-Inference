# C05 follow-up: memory modes, dynamic offsets and value preservation

Branch `pc-next/c05-memory-mode-vectorization` stacks on `67cba76`; the pinned
NIR vectorizer/AMD callback remain the runtime control. The new fixture executes
1,890 shapes and 15,120 access/value checks: SSBO/global/shared/UBO loads,
SSBO/global/shared stores, 8/16/32-bit components, alignments 1/2/4/8/16,
constant/dynamic bases, two/three/four-component tails, normal/volatile/barrier
conditions. The fixture canonicalizes constant/algebraic address expressions
before the real vectorizer, as a prepared NIR input. Every sampled dynamic base
is evaluated at eight invocation indices. No blanket combine rule is added.

242 shapes merge and 1,648 retain their original memory instruction count.
Volatile accesses and mutable accesses across barriers remain separate. For
loads, the CPU oracle evaluates actual NIR ALU/load graphs over deterministic
byte memory and compares all returned component values. It checks that original
requested bytes remain covered. Stores preserve both the exact written-byte
set and all written values. The oracle uses linked NIR constant-op semantics
for ALU nodes; it is independent of the vectorizer, not an independent GPU ALU.

One shape contains a callback-permitted padded NIR read within the fixture's
allocated byte range. This is recorded rather than claiming all read-byte sets
must remain identical. This finite fixture uses bounds-checked/robust mode inputs
and allocated backing; it does not execute robust lowering against actual
buffer/page ends, prove Vulkan robustness conformance, or model bus widths.
Earlier failed oracle attempts retained in private outputs include reading the
undefined upper half of a 32-bit constant union, reversed store-global fixture
operands, and treating the permitted padded read as an error. These are fixture
corrections, not changes to the pinned compiler or relaxed store correctness.

Accepted output: `.local/pc-c05-values-final`. Reproduce with
`check_memory_modes.py` and the same arguments as `check_memory_vectorize.py`.
No concrete missing legal vector rule is established by this corpus; that is
not evidence that all opportunities are exhausted. ACO resource/encoding and
hardware bounds, hazards and runtime performance remain separate. Manual CPU
only; no PS5, native execution, network, application changes, CI or cache enablement.
