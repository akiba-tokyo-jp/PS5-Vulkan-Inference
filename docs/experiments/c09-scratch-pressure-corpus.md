# C09: expose real spills while retaining the established scratch ABI

Disposition: no new allocation/recomputation heuristic justified. The branch
extends the C03 actual ACO corpus to 320 simultaneously live loaded values,
adds the real two-SGPR private-segment base required by buffer scratch, and
makes zero-spill versus forced-spill acceptance explicit. This fixture correction
does not change the driver ABI or allocator.

On 2026-10-23 all 16 arms passed actual ACO IR/live-variable/allocated-register
validation, wait handling and host instruction encoding. Both waves and both
scheduler arms have zero spills/scratch for 8/64/192 live loads. At 320 live
loads both waves spill 65 VGPR values and allocate 256 VGPRs. Wave32 reports
9216 scratch bytes/wave; Wave64 reports 1024. These are compiler-modeled resource
counts; a spill counter is not physical memory traffic, and the waves' differing
scratch allocation is not a runtime winner. All arms retain buffer scratch with
zero flat-scratch instructions. The existing Wave32 scheduler reduces encoded
size 5440 to 5432 bytes and waitcnt count 130 to 128 in this forced-pressure
fixture; Wave64's counts are unchanged. This is existing behavior, not an
achieved downstream optimization.

Reproduce: `check_host_aco.py` with the configured host build and the isolated
ACO objects built by `build_host_aco.py`. Accepted private output:
`.local/c09-scratch-final2`. The earlier fixture supplied a descriptor instead
of the required two-SGPR base; its explicit validation failure remains in
`.local/c09-scratch` and does not indicate a pinned allocator defect.

The maintained corpus makes future spills, scratch bytes, register demand,
modeled waves, wait instructions and code size reviewable. No particular
recomputation change has shown a better corpus-wide tradeoff, so the upstream
allocator/scheduler remains the control. Runtime performance/numerics, native
scratch addresses and long-lived GPU behavior remain unqualified. No console,
native execution, application relink, new profile, capability change or CI;
caches remain disabled.
