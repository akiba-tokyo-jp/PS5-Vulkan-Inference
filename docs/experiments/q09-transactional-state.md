# Q09: publish native state only after successful setup

Branch: `experiment/q09-transactional-state`. Control: Q08 at `51483b6`.
Candidate patch: `0007-ps5-transactional-shared-state.patch`.

Shared tessellation ring and off-chip parameter programming now runs through
one checked helper under the existing submit lock. An unsuccessful prerequisite
wait stops before setters; setter failure latches the shared fault and prevents
dependent submission. Cached values change only after the corresponding native
setter succeeds. A later failure does not attempt to undo a possibly accepted
native state change or replay work.

Manual PC verification on 2026-10-23:

- Nine actual-function CPU cases passed: no tessellation, full setup, repeated
  setup, changed ring, wait failure, ring setter failure, later off-chip failure,
  rejection after a fault and off-chip-only setup.
- Native setters and waits were CPU stubs. Tests checked call order/counts,
  unchanged cached values on failed setup, and the shared fault reason.
- The dependency-closed PS5 source cross-compiled on the PC with the complete
  inherited five-unit closure. Original inputs and unrelated members remained
  intact.

Run `check_shared_state.py` with the patched command-stream source and a host
Clang. This is primarily a shared-driver correctness/compatibility change;
it is not a demonstrated inference hot-path optimization. No PS5 connection,
execution, deployment or CI occurred. Persistent caches remain disabled.
Native API failure behavior is still unqualified. Roll back this patch while
retaining Q08's process-global fault and lifetime policy.
