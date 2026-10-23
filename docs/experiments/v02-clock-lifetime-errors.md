# V02: clock-helper ownership and error-bearing calibration

Status: source implemented; eight actual-function PC CPU cases passed. Native
calibration reliability and perturbation remain unmeasured under the current
console prohibition.

The helper still submits an ordered bottom-of-pipe timestamp and holds the submit
lock, so it can perturb a busy queue. It is for calibration, while in-stream
timestamp queries remain the operation-timing method. The historically observed
100 MHz counter implies 10 ns ticks, not 10 ns accuracy or a stable GPU clock.

The patch rejects lost queues before touching helper storage, rechecks under the
lock, saturates its finite CPU deadline, and latches the existing shared fault
on timeout or submit failure. Ambiguous GPU-owned words/value storage stays
retained through the process queue and cannot be overwritten by another helper.
The ordinary OS title-close boundary remains the final cleanup; no reset or
retry is added.

`radv_ps5_winsys_get_timestamp` returns a separate success boolean and writes the
output only on success. RADV's existing `get_timestamp` callback now propagates
failure as `VK_ERROR_DEVICE_LOST` on the PS5 path, which the common Vulkan
calibration implementation can return. Zero remains a valid counter value.
Other platforms and in-stream timestamp APIs are unchanged.

The host fixture extracts both actual functions and covers host modeling, valid
zero, unavailable queue, preexisting fault, submit failure, timeout without output
publication, no reuse after ambiguous completion, and an overflow-edge deadline.
All native calls are CPU stubs. A native fixture must later verify wrap/valid-bit
semantics, monotonic host bracketing, deviation, helper isolation and fault
propagation before calibration is used for release comparisons.

Rollback restores both the original helper and matching callback object together;
never mix only the helper half with an old callback that fabricates success.
