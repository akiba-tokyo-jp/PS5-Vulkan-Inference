# M01 bounded bitmap range search

Patch [0009](../../driver/mesa/patches/0009-ps5-granule-word-search.patch)
replaces bit-at-a-time checking and marking with intersected-word masks and
occupied-run skips. First-fit, highest-address capture and exact replay
placement remain identical. No next-fit hint or extra persistent metadata is
introduced. Upstream allocator provenance and notices remain preserved through
[UPSTREAM.md](../../UPSTREAM.md).

The independent factor is the allocator patch alone over the common Q09
runtime control (Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0`). This branch
also retains M05, M04 and the fresh-dependency builder as explicit common
prerequisites; M01 does not replace their ownership or arithmetic policy.

The [actual-function checker](../../driver/mesa/check_granule_allocator.py)
applies the patch to a private control copy, instruments bitmap accesses only
in the generated fixture, and compares both implementations to an independent
byte-per-granule oracle. Both ordinary and fail-fast UBSan builds passed
512,357 operations: 1,022 exhaustive maps, 44,688 boundary cases and 240,000
randomized allocation/free/top/exact steps. These categories overlap in the
reported operation count; they must not be added to invent another total.

| Declared trace | Reference bitmap accesses | Candidate bitmap accesses |
| --- | ---: | ---: |
| Dense exhausted low or top | 131,072 | 2,049 |
| Full-range allocation | 262,144 | 4,096 |
| Full-range release | 131,072 | 2,048 |
| Fragmented highest-address search | 1,513,832 | 2,735 |

Across these host fixtures the largest candidate operation used 4,096 bitmap
accesses. This is metadata work, not a CPU timing or whole-application speedup.
Private evidence is `.local/m01-granule-host-002/result.private.json` and
`.local/m01-granule-ubsan-001/result.private.json`. The patch SHA-256 is
`39675f481770bc19bfe0d5c4b19b30c776790cd25f7c641335899c1674b097f0`.

No console access, driver loading, native execution, deployment or CI occurred.
Persistent caches remain disabled. Native allocation/map behavior, fragmentation
under real workloads and end-to-end performance remain unqualified.
