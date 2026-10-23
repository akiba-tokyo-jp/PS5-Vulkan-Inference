# Q10: existing timeline point reuse validation

The existing Mesa timeline wrapper already reuses binary synchronization points
from `free_points`. This change adds a manual CPU checker for that behavior; it
does not change the runtime, replace the wrapper, add a cache, or qualify native
timeline scheduling or performance.

The control is Mesa revision `1ba9874f478657ccf6da72ce55f0260164cc0bd0`,
[`src/vulkan/runtime/vk_sync_timeline.c`](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/vulkan/runtime/vk_sync_timeline.c),
supplied by the upstream PS5 Mesa tree.
The checker verifies the complete supplied source against that pinned Git blob
and extracts these five functions unchanged:

- `vk_sync_timeline_state_ref`
- `vk_sync_timeline_alloc_point_locked`
- `vk_sync_timeline_ref_point_locked`
- `vk_sync_timeline_unref_point_no_unref_state_locked`
- `vk_sync_timeline_unref_point_locked`

The generated fixture preserves the complete original Intel copyright and
permission notice, including its warranty disclaimer. Allocator, binary-sync,
list and state-release services are CPU test doubles. The GC entry returns a
controlled result; real pending-point garbage collection is outside this test.

## Host evidence

The optimized build and a separate fail-fast UndefinedBehaviorSanitizer build
passed with identical results using Clang 23 from
`llvm-mingw-20261006-ucrt-x86_64`, with `-O2 -Wall -Wextra -Werror`.

| Check | Actual host result per build |
| --- | --- |
| Warm reuse cycles | 10,000, with 1–64 simultaneously acquired points |
| Warm point acquisitions from the existing free list | 324,616 |
| High-water point allocations | 64 |
| Additional warm point allocations | 0 |
| Additional warm binary-sync initializations | 0 |
| Warm binary-sync resets | 324,616 |
| GC stub calls in high-water plus warm cohort | 324,680 |
| Successful point acquisitions across all cases | 324,685 |
| Final state references before fixture teardown | 1, the retained owner |
| Explicit failure paths | 4 |
| Named lifecycle/failure cases | 9 |

The high-water phase acquires 64 points before returning them to the free list.
Each warm cycle then acquires its requested width before releasing any point.
The actual allocation function selects the existing first list entry, resets
the binary sync before unlinking it when a reset callback exists, stores the
new value, sets the initial point reference and takes one state reference.
The fixture checks list integrity, exact reused identities, changed values,
reset payloads and a constant 64-allocation high-water mark after every cycle.

Failure injection covers GC error, host allocation failure, binary-sync init
failure and binary-sync reset failure. Each preserves the caller's output
pointer and state-reference count. Init failure frees its newly allocated point.
Reset failure retains the old value and free-list membership without unlinking
or reallocating; a later successful retry acquires that same point. A separate
case verifies reuse when the binary sync has no reset callback.

Reference tests add two extra point references. They verify that these do not
add state references, intermediate releases do not recycle the point, and the
last release alone returns it to the free list and drops its implicit state
reference through a controlled state-release service. All fixture allocations
are accounted for and freed during synthetic teardown; real final-state
destruction and synchronization are not exercised.

These counts demonstrate existing allocation amortization in the extracted
control flow. They are not timings, a newly achieved optimization, native
semaphore qualification, or evidence of faster application inference.

## Reproduction and provenance

Run the checker manually from this repository, using a fresh private output
directory:

```powershell
python driver/mesa/check_timeline_reuse.py `
  --timeline-source C:/Users/User/ps5-ai/vendor/PS5_Mesa/src/vulkan/runtime/vk_sync_timeline.c `
  --clang C:/Users/User/ps5-ai/toolchain/llvm-mingw-20261006-ucrt-x86_64/bin/clang.exe `
  --out .local/q10-timeline-reuse-host-fresh
```

The completed evidence is in `.local/q10-timeline-reuse-host-002/`:
`result.private.json`, `timeline.c`, compiler command files and compilation/run
logs. These generated files and executables stay private and ignored.
The selected counts and input hashes are retained in
[the result record](q10-timeline-reuse-results.json).

| Input | SHA-256 |
| --- | --- |
| Pinned timeline source | `f0c5e3897af2d86d48ea96aedf60e3c4ec194d67c7a9b23fa837513e72a76208` |
| Generated fixture | `50c8492c94c9793fb6ea4abe2ab1d6c5ac2dfc6e72a1891344c6154216e49435` |
| Clang executable | `ee85bef2c733e24a26c22be3df94bd631cf9528a048fce91241c182a936737fe` |

No driver source, binary profile, client executable or persistent-cache policy
was changed. No driver was loaded; no application was relinked; no console,
network, deployment, cross-build or CI operation occurred.

## Remaining Q10 boundary

Retain Mesa's existing generic timeline wrapper as the control. A complete
future corpus still needs real pending-point GC, point installation, already
signaled values, concurrent waiters, wait-before-signal queue scheduling,
multi-queue dependencies, failed completion and destruction ordering. Native
semantics, target benefit and non-regression remain unqualified. The CPU fixture
does not justify changing those paths or introducing a separate native timeline
backend.
