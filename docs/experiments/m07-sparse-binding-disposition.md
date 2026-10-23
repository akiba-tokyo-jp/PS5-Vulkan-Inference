# M07 — Sparse-binding range coalescing

Disposition: conditional and not safely actionable now. No identified real sparse
client and no transactional prior-binding rollback ledger were supplied. Existing
buffer coalescing must be credited; do not add a speculative duplicate coalescer.

Pinned Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0:
* src/amd/vulkan/radv_queue.c:radv_sparse_buffer_bind_memory (39–83) ALREADY
  combines consecutive binds to the same memory when resourceOffset and
  memoryOffset are contiguous; consecutive contiguous unbinds are combined too.
  radv_sparse_image_opaque_bind_memory dispatches its binds individually;
  image subresource binding has format/pitch/extent-sensitive handling.
* radv_queue_submit_bind_sparse_memory (188–219) waits for submission waits before
  changing CPU bindings when has_sparse_cpu_binds and binds/waits are present.
  Keep that wait-before-map ordering, including all earlier work using old maps.
* src/amd/vulkan/winsys/ps5/radv_ps5_bo.c:radv_ps5_buffer_virtual_bind validates
  the parent sparse range, then dispatches bind/unbind to platform helpers.
* src/amd/vulkan/winsys/ps5/radv_ps5_platform.c:radv_ps5_vrange_bind maps backing
  physical+offset at the target VA; radv_ps5_vrange_unbind iterates up to 2 MiB
  pieces mapping the same shared backing returned by radv_ps5_zero_block.
  A failure after earlier mappings returns false; no old-binding snapshot is
  restored. The canonical Q09 control retains this immediate-map design.
* src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c:radv_ps5_describe_gpu enables sparse
  CPU binds but sets has_sparse_prt=false. Its shared unbound block is initially
  cleared, yet later reads may see values written through another unbound alias.
  Strict zero/nonresident PRT semantics are not established or advertised.

Current 0010 M04 checked cleanup retains uncertain owned mappings and backing;
m08 ownership changes validate placed aliases/import ordering. Neither adds a
sparse prior-map journal or atomic multi-bind rollback. Quarantine is not proof
that a failed sequence restored every earlier sparse binding. Coalescing across
gaps, differing backing/offsets, overlaps, permission classes, waits or image
layout units is unjustified. A future real-client trace and map oracle must
establish an actual remaining opportunity, preserve order/alias behavior, and
prove rollback for partial mapping changes before any additional coalescing.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
