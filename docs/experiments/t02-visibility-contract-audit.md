# T02 — CPU/GPU visibility producer/consumer audit

Disposition: source matrix complete; no flush removal or range batching is
qualified. Preserve current conservative explicit operations and documented
coherent-memory contract. Source inspection alone does not qualify every alias
or prove a new producer/consumer pair coherent.

Pinned source: Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0; canonical Q09
control under .local/q09-native-compile-001/source in PS5-Vulkan-Inference.
Paths below are relative to either matching Mesa tree.

Producer -> consumer / resource / current action / proof boundary

CPU command construction -> GPU CP
  winsys/ps5/radv_ps5_cs.c:radv_ps5_copy_streams and submit assembly copy command
  words into a ring/dedicated Direct range and append completion words.
  winsys/ps5/radv_ps5_platform.c:radv_ps5_submit calls radv_ps5_cpu_flush on exactly
  count*sizeof(uint32_t) bytes before sceAgcDriverSubmitDcb. Retain copy -> flush
  -> submit order, 64-byte line coverage and command-range lifetime.

CPU marker initialization -> GPU completion write -> CPU poll
  winsys/ps5/radv_ps5_winsys.c:radv_ps5_queue_create writes 0 then flushes the
  marker; radv_ps5_queue_poll flushes/evicts its cache line before reading it.
  winsys/ps5/radv_ps5_cs.c:radv_ps5_completion_words emits RELEASE_MEM event20,
  index5, GCR0x30c then sequence-low32 data. Q09 also retains the submitted
  snapshot correctness boundary; a CPU flush does not replace that ordering.

CPU clock sentinel -> GPU timestamp -> CPU readback
  winsys/ps5/radv_ps5_cs.c:radv_ps5_read_gpu_clock writes UINT64_MAX, flushes it,
  submits RELEASE_MEM timestamp words, then flushes the value before each read.
  Retain sentinel visibility, completion detection and serialized scratch-page
  use; the host model's immediate write is not GPU coherency evidence.

CPU required-zero initialization -> GPU first access
  winsys/ps5/radv_ps5_bo.c:radv_ps5_buffer_create uses memset(cpu,0,logical size)
  then cpu_flush for GTT or ZERO_VRAM. platform.c:radv_ps5_zero_block initializes
  and flushes its 2 MiB shared backing before exposing it to sparse mappings.
  Retain both data initialization and publication ordering; see T03.

Application CPU writes / GPU writes -> ordinary mapped Direct BO access
  radv_physical_device.c:radv_physical_device_init_mem_types advertises coherent
  host-visible types. winsys/ps5/radv_ps5_winsys.c:radv_ps5_describe_gpu cites historical coherence
  probes. radv_device_memory.c:radv_FlushMappedMemoryRanges and
  radv_InvalidateMappedMemoryRanges are no-op success functions. Thus this path
  relies on that coherent-memory contract and correct Vulkan host/device
  synchronization; it does not perform per-range CPU cache maintenance here.
  No new native evidence is supplied for all access patterns by this audit.

Application-owned imported pointer -> GPU and CPU
  winsys/ps5/radv_ps5_bo.c:radv_ps5_buffer_from_ptr grants GPU permission through
  platform.c:radv_ps5_memory_grant_gpu (Mprotect). Permission changes do not
  establish producer/consumer visibility. M08 creates metadata before changing
  permission; failure/destroy preserve application ownership. There is no new
  import cache operation or new coherence qualification in M08.

CPU placed alias -> original GPU VA, and alias teardown
  bo.c:radv_ps5_buffer_map + platform.c:radv_ps5_memory_map_at map owned Direct
  backing at an extra CPU address; GPU VA remains the original mapping.
  map/unmap do not add a data flush. M08 rejects invalid/failed-cleanup mapping
  classes; M04 checked unmap/free retains failed mappings and accounting.
  Alias lifetime correctness is separate from proof of cache visibility.

Earlier GPU accesses -> sparse CPU remap -> later GPU access
  radv_queue.c:radv_queue_submit_bind_sparse_memory resolves waits before
  immediate CPU mapping changes; bo.c:radv_ps5_buffer_virtual_bind dispatches
  platform bind/unbind. Retain waits and shared-zero semantics. Mapping-service
  page-table behavior is not replaced by CPU CLFLUSH and no PRT claim follows.

platform.c:radv_ps5_cpu_flush covers all intersecting 64-byte lines with
CLFLUSHOPT between MFENCE operations. Its writeback plus eviction roles differ
by direction; UMA alone is not permission to remove either role. Any future
batching must prove identical mapping/ownership class and transition point,
known dirty ranges and line coverage, no intervening relevant producer/consumer,
and unchanged fence/publication ordering. Keep marker reads and completion cache
actions distinct from command dirty-range batching. No such redundancy proof
or target visibility fixture exists in this audit; retain the control sequence.

Source prefixes: all winsys/ps5 paths above are under src/amd/vulkan/;
radv_device_memory.c, radv_physical_device.c and radv_queue.c are in that same
directory. Current M04/M08 patch names and hashes are captured in the inventory.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
