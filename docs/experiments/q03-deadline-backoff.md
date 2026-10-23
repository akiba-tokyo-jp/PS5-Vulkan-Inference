# Q03: bounded adaptive polling and deadlines

Branch: `experiment/q03-deadline-backoff`. Runtime control: Q02 at `3d0bb59`.
Candidate patch: `0004-ps5-deadline-backoff.patch`.

The original 1.5 ms maximum initial spin window remains, clamped to the actual
deadline without overflowing addition. Subsequent sleeps back off from 50 us
to a capped 1000 us and restart at 50 us after observed progress. Requested
sleeps are limited by remaining time; sub-microsecond tails poll instead.
WAIT_ANY sleeps and condition deadlines use the same bounded arithmetic. OS
scheduling can still delay a return; no strict wall-time guarantee is claimed.
The existing 10-second no-progress watchdog remains.

Manual PC verification on 2026-10-23:

- Eight actual queue-wait function cases passed with deterministic CPU time and
  completion stubs: already complete, expired/short/long timeout, progress,
  success after spin, no-progress watchdog and near-maximum timestamp arithmetic.
- The ten actual sync-function cases and two real host condition/thread cases
  continued to pass. Poll-count reductions from Q02 were preserved.
- The dependency-closed PS5 source cross-compilation completed on the PC;
  archive layout and unselected members remained intact.

Use `check_queue_wait.py` with the patched winsys source and a host Clang, and
`check_sync_wait.py` for the sync arm. GPU latency/CPU-use tradeoffs and real
scheduler tails remain unqualified. No PS5 connection, execution, deployment or
CI occurred. Keep persistent caches disabled. Roll back the policy patch alone
if later standalone testing finds a slowdown; retain Q01/Q02 correctness work.
