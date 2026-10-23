# Q08: process-global submission faults and retained ownership

Branch: `experiment/q08-shared-queue-faults`. Control: Q07 at `78e2d65`.
Candidate patch: `0006-ps5-shared-queue-faults.patch`.

The process queue latches its first fault reason and wakes sync waiters once.
A registered process-lifetime platform callback propagates asynchronous kick
errors without adding a platform query to every marker sample. Queued API work
rejects a lost queue; the no-progress watchdog latches a wait fault. The accepted
sequence is recorded separately from a sequence published before AGC submission,
so an ambiguous multipart submission is not described as fully accepted.
No sequence rollback or submission retry is introduced.

On a fault, ring retirement and BO destruction retain owned resource metadata,
backing and accounting for normal OS close. Imported host memory remains the
application owner's responsibility and must stay alive through that boundary.
Existing RADV per-device error propagation remains in place; this adds the
shared queue state rather than replacing it.

Manual PC verification on 2026-10-23:

- Eight real PC threads made 80,000 calls to the actual fault-latch helper;
  the first reason and exactly one notification were retained.
- Actual platform callback, kick-failure, ring-retirement and BO destruction
  functions passed CPU fixtures. Four BO classes were retained on fault and
  all four preserved their normal cleanup behavior without a fault.
- The 25 platform-initialization, eight queue-wait and ten sync-function/two
  real host-condition checks continued to pass. Matching controls were also
  accepted by the common fixtures.
- The dependency-closed PS5 source compiled on the PC. An initial unsupported
  FD-stub guard compile error was retained privately and corrected; the next
  complete compile passed with all five intended PS5 units rebuilt.

Run `check_queue_fault.py --source <patched-source-root> --clang <host-clang>
--out <fresh-local-folder>` and the matching prior checkers. Multipart execution,
native error delivery and PS5 concurrency remain unqualified. Native adapters
must implement the new callback registration symbol before client relinking;
do not preserve an old adapter and claim this feature is present. A04 owns the
explicit adapter contract/integration gate. No PS5 connection, execution,
deployment or CI occurred. Persistent caches remain disabled. Roll back this
independent source patch; uncertain native work must still retain resources.
