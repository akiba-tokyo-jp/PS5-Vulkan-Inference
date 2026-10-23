# M04 transactional cleanup and retained ownership

This independent change stacks on M05 and the common runtime Q09 control at
Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0`. The separate dependency-builder
prerequisite is commit `94d101d` (locally cherry-picked as `e327eaf`). Upstream
implementation and notices remain credited by [UPSTREAM.md](../../UPSTREAM.md).

Patch [0010](../../driver/mesa/patches/0010-ps5-transactional-memory-cleanup.patch)
adds checked cleanup entry points alongside the legacy void wrappers:

- `radv_ps5_memory_free_checked`
- `radv_ps5_vrange_release_checked`
- `radv_ps5_memory_unmap_at_checked`

BO accounting is decremented only after alias teardown, mapping removal and
physical release succeed. A failed reservation has no speculative unmap
fallback. Failed cleanup latches the memory descriptor, retains its backing
and virtual granules, and notifies the existing process-lifetime queue fault
callback. One fixed-size first-failure record is preserved without allocating
on the error path. Failed allocation rollback also uses checked cleanup;
physical-only ownership can survive a failed map, and an unsuccessful rollback
keeps its BO metadata and physical accounting. No failed descriptor is retried.
Normal process close owns the retained resources.

The [actual-function CPU checker](../../driver/mesa/check_memory_cleanup.py)
passes 32 deterministic native-platform/BO scenarios and four retained-cleanup
retry checks. Injected errors cover unmap, Direct release, replay reservation,
wrong reservation address, placed alias replacement, sparse release, imported
memory and already-lost queues. Six additional actual allocation-function cases
exercise early size rejection, Direct allocation failure, failed map rollback,
physical-only release failure and wrong-address unmap/release failure. It checks
that retained allocations cannot also
be marked reusable or removed from accounting. These are CPU stubs, not native
kernel behavior. The host adapter also checks mmap/munmap outcomes in source;
that adapter's actual OS failure paths have not been exercised here.

Four PS5 winsys translation units cross-compile on the PC using redirected Q09
commands (`.local/m04-native-compile-003`); CPU artifacts are in
`.local/m04-construction-cpu-001`. The final M01/M04/M05/M08/M06 composition
rebuilt all six affected translation units with fresh dependency inventories;
only those six archive occurrences changed. Evidence is recorded in
[M06](m06-single-pool-budget.md). Adapter version/capability checks must require the
new checked symbols before a future client relink; retaining old wrappers does
not qualify an old native allocator with no cleanup status.

No console access, driver loading, deployment, native execution or CI occurred.
Persistent caches remain disabled. Native cleanup semantics and application
compatibility remain pending; deliberately inducing unsafe GPU faults is not a
qualification procedure.
