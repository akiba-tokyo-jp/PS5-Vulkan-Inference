# M02 — Bounded Direct-memory reuse and small-allocation arenas

Disposition: the internal oversize submission-buffer slice is implemented and
PC checked by Q06 commit `1c78b4f`; PS5 qualification remains prohibited and pending. This is not an external
BO pool, not a new VkDeviceMemory allocator, and not general small-object arenas.
No M02 runtime change is made by this audit.

Source: Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0, inspected in
the pinned Mesa checkout. The matching canonical Q09 control is
the matching private Q09 source overlay.

* src/amd/vulkan/winsys/ps5/radv_ps5_bo.c:radv_ps5_buffer_create allocates
  ordinary backing through radv_ps5_memory_alloc[_replayable], initializes
  required ZERO_VRAM/GTT contents, and accounts BO backing bytes. Virtual,
  replayable and imported classes have distinct paths and must remain distinct.
* src/amd/vulkan/winsys/ps5/radv_ps5_cs.c:radv_ps5_queue_claim allocates a
  dedicated Direct block for submissions larger than half the ring;
  radv_ps5_queue_retire frees dedicated blocks only when record.seq <= completed.
  This is a concrete internal churn point suitable for bounded Q06 reuse.
* src/amd/vulkan/radv_shader.c:radv_create_shader_arena already obtains a BO
  backing an arena; radv_shader arena block/free-list helpers suballocate it.
  src/amd/vulkan/radv_descriptor_set.c:radv_alloc_descriptor_pool_entry and
  radv_descriptor_set_create already allocate sets within descriptor pools.
  A second general arena must first identify an uncovered allocation class.

Q06 acceptance boundary: at most one retained block of at most 16 MiB in the
single process queue; insertion only after its submitted sequence is proven
complete; exclusive transfer from retired record to cache and cache to claim;
compatible window/alignment/capacity; no replacement of a retained block before
checked cleanup succeeds; queue-fault and ambiguous-submit resources never enter
the cache. Preserve all used command words and completion packets and the
existing CPU flush before submission. Do not infer cache cleanliness from
retirement. A skipped OS free must remain represented as owned backing.

The current radv_ps5_allocated_bytes counter is updated by BO create/destroy,
whereas queue internal Direct allocations bypass that BO path. Therefore the
16 MiB retained allowance must be reported independently; unchanged BO counters
do not prove unchanged total retained Direct memory. M04 checked cleanup and M08
mapping ownership are prerequisites to enlarging this scope. The rest of M02
remains conditional on a real uncovered class and bounded allocation/retirement,
initialization, pressure and non-regression evidence. No broad speedup is claimed.

Q06's own actual claim/retirement checker passed 50,000 deterministic ownership
cases, 10,000 warm dedicated reuse cycles with zero additional Direct allocations,
a three-to-one overlap-wait case and cleanup failure retaining two allocations.
Its complete five-unit release dependency closure cross-compiled on the PC.
These checks belong to the independent Q06 evidence; this audit did not rerun
them. The source delta is `0012-ps5-bounded-submission-memory-reuse.patch` on
`review-next/q06-submission-memory-reuse`. Rollback removes that factor while
retaining checked retirement; general small-object arenas remain conditional.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
