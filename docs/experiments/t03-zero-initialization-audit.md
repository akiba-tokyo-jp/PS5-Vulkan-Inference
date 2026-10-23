# T03 — Required zero initialization

Disposition: required-zero audit complete; retain existing memset/flush. No clean
state cache, GPU-clear replacement or skipped-zero optimization is justified now.

Pinned Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0:
src/amd/vulkan/winsys/ps5/radv_ps5_bo.c:radv_ps5_buffer_create clears exactly the
logical requested size and calls radv_ps5_cpu_flush when RADEON_FLAG_ZERO_VRAM is
set OR the domain includes RADEON_DOMAIN_GTT. This is not conditional on observed
first application writes. The source records the historical stale event-status
failure (submit_count_equal_zero reading stale 1), so event/read-before-write
behavior makes uninitialized reuse unsafe. A completed GPU operation establishes
retirement, not clean bytes; a reused block is dirty unless proven otherwise.

src/amd/vulkan/winsys/ps5/radv_ps5_platform.c:radv_ps5_zero_block allocates 2 MiB,
maps it, clears and flushes the full block before storing its shared physical
handle. radv_ps5_vrange_unbind aliases this backing repeatedly. It is initially
zero but later writes through unbound aliases may modify it. With
has_sparse_prt=false and no residencyNonResidentStrict guarantee, this design
does not promise perpetually zero nonresident reads. Never merge that contract
with ZERO_VRAM/GTT first-use initialization.

Imported host pointers remain application-owned and are not cleared on import;
placed aliases expose existing backing and are not new logical zero allocations.
M04 quarantine and M08 import/alias lifetime checks preserve those distinctions
but do not create clean-state metadata. External and replay-visible memory must
not inherit Q06's internal command-buffer policy.

Q06 may reuse a retired private command block only if every submitted dword in
its explicit count is overwritten and published before GPU consumption. That
does not establish that unused capacity is clean or permit bypassing ordinary
BO-required zeroing. Any later clean-cache or ordered GPU-clear design needs a
specific allocation class, byte coverage/dirty tracking, initialization failure
state and completion-before-first-access proof plus target readback evidence.
No such implementation or native qualification is provided by this audit.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
