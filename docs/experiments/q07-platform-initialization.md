# Q07: checked queue and kick-worker initialization

Branch: `experiment/q07-platform-initialization`. Control: Q03 at `f31b912`.
Candidate patch: `0005-ps5-platform-init-errors.patch`.

Queue synchronization initialization now checks the fallible mutex/condition
paths and unwinds only initialized objects. The futex constructor remains on
its existing infallible memory-only path. Kick initialization occurs before
command flush/AGC submission. Mutex, condition or thread creation failures
cannot report a successful submission. Signaling, worker wait and suspend
errors are latched; later submissions reject that failed worker without retry.
The statically linked worker and its joinable handle intentionally have process
lifetime and are retained until normal OS close, rather than being destroyed
by an unrelated VkDevice teardown.

Manual PC verification on 2026-10-23:

- Actual initializer/submit/worker functions passed 13 CPU-stub cases on the
  fallback-mutex path and 12 on the futex path. Cases inject each initializer
  failure, AGC error, signal error, worker suspend/wait error and lock failure.
  Initialization failures made zero submission/flush calls, including a repeat
  call proving no hidden reinitialization/retry.
- The complete changed dependency closure cross-compiled on the PC: platform,
  winsys, BO, command stream and sync. The immutable input archive and unrelated
  member occurrences were preserved.
- All native API names in these failure tests were local CPU stubs; no console
  connection, GPU action, deployment or CI occurred.

Run `check_platform_init.py` against both patched source files and a host Clang.
Asynchronous failure still requires the separate shared-queue fault/retention
work Q08 before integration; this branch is not production qualification.
Native scheduling and public API behavior remain unverified. Persistent caches
stay disabled. Roll back the candidate independently and retain normal OS close
as the lifetime boundary for ambiguous work.
