# M03 — Per-BO completion tracking where it is used

Disposition: source-audit complete; universal per-BO tracking is not justified
by the current call graph. Retain the global completion bound. No runtime change.

Exact callback spelling is bo_wait_for_idle, not buffer_wait_for_idle. A scan of
all normal source .c/.h files under src/amd/vulkan at Mesa revision
1ba9874f478657ccf6da72ce55f0260164cc0bd0 finds exactly ONE callback dispatch
expression, in layers/radv_utrace_layer.c:122, radv_utrace_read_timestamp. It is
guarded by offset_B == 0, so only the first timestamp in that reader waits.
Outside the tracing layer the normal RADV tree has ZERO callback dispatches.
There are two backend implementations and two callback registrations (PS5 and
amdgpu), plus one winsys interface declaration; these are not consumer calls.
The separate CP-DMA wait-for-idle API is not this callback and must not be counted
as per-BO completion use. Exact inventory is in [the source inventory](memory-conditional-source-audit.json).

src/amd/vulkan/winsys/ps5/radv_ps5_bo.c:radv_ps5_bo_wait_for_idle ignores its BO
argument and waits for atomic queue.submitted_seq through
radv_ps5_queue_wait_seq(..., OS_TIMEOUT_INFINITE).
src/amd/vulkan/winsys/ps5/radv_ps5_cs.c:radv_ps5_cs_add_buffer is a no-op because
buffers remain resident for their lifetime. It does not establish a last-use
ledger. The canonical Q09 control retains these semantics.

Adding a sequence to every BO would require complete primary/secondary command
use, raw-address/BDA, submission and resource-lifetime attribution. The existing
single diagnostic reader does not establish a hot inference bottleneck or offset
that overhead. Q06 can retire its own dedicated command blocks by their existing
in-flight records without a universal per-BO ledger. Reopen M03 only for a real
consumer whose narrower wait saves more host work than complete tracking costs.
No tracing latency or application performance was measured by this audit.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
