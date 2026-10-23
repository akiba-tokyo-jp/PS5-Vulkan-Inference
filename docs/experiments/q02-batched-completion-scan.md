# Q02: one completion snapshot per wait scan

Branch: `experiment/q02-batched-completion-scan`. Runtime control: Q01 at
`01fb34a`, with the retained completion-snapshot correctness prerequisite.
The independent change is `0003-ps5-batch-completion-scan.patch`.

Wait-many first checks predicates that do not need GPU completion, allowing an
already satisfied host WAIT_ANY to return without sampling the marker. If GPU
completion is needed, one valid queue snapshot serves the full predicate pass.
Locks, submitted/pending semantics and deadline handling remain explicit.

Manual PC verification on 2026-10-23:

- The same ten actual-function CPU cases and two real host condition/thread
  checks passed. For 16 incomplete targets across two passes, marker polls
  decreased from 32 to 2. A host-ready WAIT_ANY decreased from 15 polls to zero.
- The PS5 source cross-compiled on the PC. Comparing all 704 member occurrences
  with Q01's built archive found exactly one changed member: PS5 sync. Every
  unrelated member was identical.
- These are control-flow/work-count and compile results, not GPU timings or
  a claim of a 16x whole-inference improvement.

Use the same `check_sync_wait.py` invocation against each arm. PS5 execution,
real GPU concurrency and performance remain unverified and prohibited. No
console connection, deployment or CI occurred; caches remain disabled. Roll
back only Q02 while keeping Q01 and the prior snapshot correctness patch.

Patch-format whitespace permits literal blank context lines; normal source and
documentation whitespace checks remain active.
