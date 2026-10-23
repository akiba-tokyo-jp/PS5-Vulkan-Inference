# T04 — Barrier/cache-action semantic proof boundary

Disposition: source ownership of synchronization actions is mapped; no action is
proven redundant and no barrier/cache/wait is removed. No complete packet plus
dependency trace or authorized target cohort was available.

Pinned Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0:
* src/amd/vulkan/radv_cmd_buffer.c:radv_barrier accumulates source/destination
  stage/access flushes for memory, buffers, image subresources and address-range
  barriers, performs image layout/queue ownership transitions and gang ordering,
  and calls radv_cp_dma_wait_for_stages for applicable transfer-producing stages.
  radv_emit_cache_flush already consumes a bitmask, clears emitted flush_bits and
  removes matching active_query_flush_bits. Credit this existing local merging.
* src/amd/vulkan/radv_cp_dma.c:radv_cp_dma_prepare emits pending cache flushes,
  applies RAW_WAIT to preserve DMA dependencies and marks final synchronization.
  radv_cp_dma_copy_memory deliberately clears CP_DMA_SYNC on its main packets
  and tracks dma_is_busy. radv_cp_dma_wait_for_idle later emits a zero-byte
  CP_DMA_SYNC packet; it is a dependency completion action, not useless copying.
  radv_emit_cp_dma also synchronizes PFP/ME where required. A fill and a copy
  therefore cannot be treated as identical packet/wait traces.
* src/amd/vulkan/meta/radv_meta_buffer.c:radv_fill_memory_internal returns
  compute shader partial-flush/vector-cache/source-access actions; inline
  radv_update_memory_cp flushes pending state before WRITE_DATA. Route selection
  and command-buffer barrier emission must be evaluated together.
* src/amd/vulkan/radv_queue.c:radv_create_flush_postamble and queue submission
  provide submission-edge cache/order behavior; initial preambles, postambles,
  queue-family and multi-part boundaries cannot be collapsed from a hot-kernel
  observation.
* src/amd/vulkan/winsys/ps5/radv_ps5_cs.c:radv_ps5_completion_words emits the
  RELEASE_MEM event20/GCR0x30c completion visibility packet; platform submit
  flushes CPU command words. These cover a different producer/consumer boundary
  from a Vulkan resource barrier. Q09's observed-completion cache does not waive
  required busy-work visibility or snapshot/resource-retirement checks.

Proof required before a future removal: name the producer write/read and
consumer read/write, resource/alias range, queue and command-part boundary,
Vulkan stage/access scope, image metadata/layout state, and every cache domain;
show that a retained earlier action implies the candidate action at the same
ordering point without an intervening relevant access. Cover RAW, WAR, WAW,
host publication/readback, image transitions, secondary command buffers and
split submissions. Equal output for one kernel and a faster timer is not that
proof. M04/M08 improve lifetime/cleanup ownership only and do not imply barrier
or cache redundancy. Keep all current control actions until such evidence exists.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
