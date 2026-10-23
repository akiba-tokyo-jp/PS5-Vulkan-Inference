# Q12: bounded sequences and shared-resource lifetime

Status: implemented and CPU checked; PS5 execution remains prohibited. The
control includes Q08 shared faults, Q04/Q05/Q06 and M04/M05. Apply
`0013-ps5-bounded-sequence-reconstruction.patch` independently after that stack.

The low-32-bit marker is expanded against the already required stable submitted
snapshot. The candidate additionally rejects a reconstruction distance larger
than the submitted sequence: before the first 32-bit wrap, an invalid future
marker could otherwise underflow the subtraction into a completion near
`UINT64_MAX`. Stale samples cannot regress the monotonic completed value.

Sequence admission occurs under `submit_lock`, before ring claim. It rejects
64-bit wrap, a completed value beyond submitted, an already lost queue, or an
outstanding window that would make the low marker ambiguous. A rejected sequence
does not mutate the output number or publish new work; it latches the shared
fault. Existing ring backpressure normally keeps the window far below this bound.

The actual poll and admission functions passed 500,000 reference cases each,
including epochs around 2^32 boundaries, plus ten explicit wrap, stale-marker,
submission-snapshot race, competing completion CAS and rejection cases. This is
a deterministic CPU interleaving fixture with atomic/native stubs, not a GPU
stress test or a proof of undocumented packet behavior. Private evidence:
`.local/q12-host-sequence-001`.
The complete five-unit release PS5 closure also cross-compiled on PC with fresh
dependency capture and unchanged unselected members. Private build evidence:
`.local/q12-native-compile-001`. Archive SHA-256:
`7625eb9748ebc8f4cd0131ee31d198a760d14b5f68c4c0abf8d3e9eed45be5e5`.

The retained invariants are:

- `submit_lock` owns sequence assignment, claims, shared GPU state and ordered
  AGC calls; sync payload fields use `sync_lock`. Signal/submission waits release
  `sync_lock` before waiting for GPU progress or taking `submit_lock`.
- A published sequence can be ambiguous until all submission calls return.
  `accepted_seq` records that narrower success condition; it is not completion.
- Only a valid completed sequence permits ring/Direct reuse. A shared fault
  rejects new work and preserves uncertain owned resources for ordinary OS close.
- Completion cache-line visibility, required release packets and the existing
  stable submitted-snapshot check remain intact. Idle polling remains a separate
  accepted candidate, to be composed and checked independently.
- The queue, kick callback, marker and ring have process lifetime. Timestamp
  helper storage has its own V02 ownership gate. No per-device destruction frees
  the shared queue or tries to reset the GPU.
- Fault notification can race a condition wait; the existing bounded monotonic
  1 ms condition deadline ensures rechecking the fault even if a broadcast is
  missed. The 10-second progress watchdog remains unchanged.

Later authorized native checks must exercise concurrent devices, reset/move,
timeline waits, ring pressure and helper ownership with exact readback and bounded
timeouts. Do not deliberately corrupt markers or cause hangs on hardware. Revert
this independent delta if any valid sequence or lifecycle case regresses; retain
the original stable-snapshot fix and conservative failure retention.
