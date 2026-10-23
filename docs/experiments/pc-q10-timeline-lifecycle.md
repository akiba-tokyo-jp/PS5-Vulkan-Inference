# Q10 PC follow-up: actual pending GC, waits and destruction

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`. The shared PC fixture
support is introduced by this branch and is the declared tooling control for
later PC-only branches. No runtime patch is introduced.

The checker verifies the pinned Mesa source, preserves its complete Intel
license and compiles all production timeline functions from conversion/init
through `wait`, unchanged. In particular, GC, point installation, reference
release, condition-wait loops, lock-drop waits, signaling and final destruction
are actual source. Allocation, binary synchronization, mutex and condition
services are deterministic host doubles. They check ownership and drive explicit
interleavings; they are not real concurrent threads or GPU synchronization.

Optimized and fail-fast UBSan builds pass 18 lifecycle/failure cases and 10,000
pending/install/GC reuse cycles. Two controlled lock-drop interleavings cover a
wait before installation and another waiter draining a point while its reference
is held. Checks include ordered GC blocking behind an incomplete earlier point,
non-draining GC refusing a waiter-owned point, draining with a retained waiter,
already-completed and unavailable values, initialization rollback, GC/wait errors,
condition errors, monotonic signal rejection and failed broadcast retaining an
installed point. Finish drains pending ownership; a remaining waiter keeps the
state alive until its final release. Every allocated host object is freed.

The first fixture compile rejected an upstream unused parameter under `-Werror`.
The final command suppresses only unused-parameter diagnostics; runtime source
is unchanged. Both the failed attempt and passing `.local/pc-q10-002` remain
private. [Selected exact hashes and counts](pc-q10-timeline-lifecycle-results.json)
record the successful fixture and compiler.

```powershell
python -B driver/mesa/check_timeline_lifecycle.py `
  --mesa-source <pinned-mesa> --clang <matching-host-clang> `
  --out .local/pc-q10-fresh
```

This extends validation of an existing mechanism; it demonstrates no new runtime
speedup and does not justify a replacement backend. Actual host scheduling,
PS5 kernel/AGC behavior, multi-queue progress, native destruction and performance
still need independent admission. No console, application, network or CI operation
occurred. Persistent caches remain disabled. Upstream provenance is retained in
[UPSTREAM.md](../../UPSTREAM.md).
