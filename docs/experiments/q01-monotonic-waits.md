# Q01: monotonic queue condition deadlines

Branch: `experiment/q01-monotonic-waits`. Build prerequisite/control:
`6516812` (A03). Runtime control is the pinned Mesa source with the existing
completion-snapshot correctness patch; the candidate adds only
`0002-ps5-monotonic-sync.patch`.

The queue now uses Mesa's `u_cnd_monotonic` type and initialization/broadcast/
timed-wait functions. Queue creation cleans up if condition initialization
fails. Wait-many returns an explicit device-lost result for a condition error,
while timeout and spurious-wakeup handling retain the predicate loop. The
condition clock now matches the monotonic absolute deadline.

Manual PC verification on 2026-10-23:

- Ten fixtures compiled and exercised the actual patched ready/wait-many
  functions with CPU queue/time/condition stubs. They cover empty waits,
  host-ready, zero timeout, finite timeout, signal, condition failure, pending
  waits and 16-object scans, including lock release on every result.
- Two additional cases used the real existing host Mesa monotonic-condition
  utility and C11 runtime: a bounded timeout and a worker-thread signal.
  The timeout elapsed 31,439,700 ns in this PC check; this is not GPU timing.
- The patched PS5 source cross-compiled on the PC with all four header-dependent
  units rebuilt. Exactly those four archive members changed.
- The immutable vendor checkout and original archive were preserved. No PS5
  connection, GPU execution, application relink, deployment or CI occurred.

Reproduce with `check_sync_wait.py --patched-source <patched-sync.c>
--host-build <matching-host-Mesa-build> --out <fresh-local-folder>`. The tool
links CPU utility libraries only, not a GPU driver. The build uses A01's complete
dependency report. Real PS5 threading/library behavior remains unverified and
requires separate permission. Keep persistent caches disabled. Roll back this
patch independently while preserving the completion-snapshot fix.
