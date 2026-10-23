# Q06 / M02: bounded completed submission-memory reuse

Status: implemented and PC checked; PS5 qualification pending and prohibited in
this task. Control: Q05 with M04 checked cleanup. Independent source delta:
`0012-ps5-bounded-submission-memory-reuse.patch`.

One process-wide slot may retain a completed dedicated command allocation up to
16 MiB (the unchanged ring size). Only a sequence proven complete can enter the
slot. A large claim may consume an adequate retained allocation; active records
and application BOs cannot enter the pool. The ordinary ring, alignment, ordered
FIFO records and 4096-record bound remain unchanged. Ring overlap scanning now
waits once for the newest overlapping sequence, covering all older overlaps on
the ordered backend.

This adds up to 16 MiB of retained physical memory per process, separately from
the existing 16 MiB ring and CPU recording caches. It is not included in per-BO
`allocated_vram`/`allocated_gtt` counters. Physical availability queries still
reflect the OS allocation. The slot has process lifetime and no claim of free
capacity or zero retention is made. Native pressure tests must include it.

If freeing an evicted or retired allocation fails, the queue latches its shared
fault and preserves both descriptors and in-flight ownership for ordinary OS
close. A failed queue rejects later claims. No ambiguous cleanup is retried.

The actual claim/retirement functions passed 50,000 deterministic ownership cases
with ring wrap, overlap and saturation, plus 10,000 repeated completed dedicated
claims with zero additional warm Direct allocations. A three-overlap fixture
reduced waits from three to one. Allocation/wait failures and a cleanup failure
retaining two allocations passed. The CPU fixture scales the ring to 1024 words
and eight records to exercise boundaries; production remains 4,194,304 words and
4096 records. These are CPU stub results, not native timings.

The complete five-unit release PS5 dependency closure cross-compiled on PC;
unselected archive members were preserved. Archive SHA-256:
`fea48c25529900673b92b332b245d6ecb96876924498f6692adf4b6648f14f18`.
Private evidence: `.local/q06-host-storage-001` and `.local/q06-native-compile-001`.

Later authorized standalone checks must compare exact command/readback output,
large/small alternating submissions, concurrent contexts, memory pressure,
retained bytes and claim/Direct-allocation CPU cost. Adopt only with bounded
retention, useful independent-driver savings and no regression. Roll back this
patch independently to immediate checked retirement and original overlap waits.
No client relink, profile activation, persistent cache or CI was performed.
