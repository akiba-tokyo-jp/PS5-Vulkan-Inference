# C03: retain occupancy-aware ACO scheduling

Disposition: no new scheduling heuristic is justified by the inspected source
and current corpus. The proposed replacement of a supposedly unaware scheduler
is withdrawn. Pinned ACO already computes demand from blocks, includes fixed and
shared-register usage, selects suitable waves, bounds instruction motion by
register demand, and validates live variables. Its memory windows and move
limits depend on occupancy. No PS5 stall measurement here establishes a better
cost constant, and higher occupancy alone is not a performance result.

The branch adds maintained manual CPU tools instead of a speculative runtime
override. `build_host_aco.py` compiles the pinned ACO sources with the configured
host NIR headers and isolated generated AMD headers. It builds no driver or GPU
loader. A verbatim extracted `ac_fill_compiler_info` avoids including hardware
discovery functions. The host-only libc++ `<algorithm>` compatibility include
and O0/debug-assertion configuration are explicit; these compiler build timings
are not PS5 pipeline compile timings. The resource fixture uses the NAVI21/GFX10.3
compiler compatibility model with existing PS5 flat-scratch/dot/wave-ID/NGG
exclusions; it does not establish physical console topology.

On 2026-10-23 the actual ACO fixture passed IR, live-variable and allocated
register validation, wait insertion and host encoding for 12 arms: Wave32/64,
8/64/192 simultaneously live buffer-load values, scheduler enabled/disabled.
The two scheduling arms had identical code/resource counts for each shape:

| Wave | Live loads | VGPRs | Modeled waves | Code bytes | Scratch bytes |
| --- | --- | --- | --- | --- | --- |
| 32 | 8 / 64 / 192 | 16 / 80 / 208 | 16 / 12 / 4 | 136 / 1028 / 2576 | 0 |
| 64 | 8 / 64 / 192 | 16 / 72 / 200 | 16 / 7 / 2 | 136 / 1028 / 2576 | 0 |

All 12 used buffer memory and zero flat-scratch instructions. These are compiler
resource/encoding observations, not shader execution, latency or correctness
measurements. The test-only sink is removed before encoding. This corpus does
not justify default wave/WGP changes, scheduling constants or general absence
of scheduling opportunities.

Reproduce with `build_host_aco.py` then `check_host_aco.py` using the pinned
source, configured host build and native build's generated AMD headers.
Private outputs: `.local/host-aco`, `.local/c03-aco-corpus-5`. Earlier failed
host setup/fixture attempts remain in `.local/c03-aco-corpus*`; they are not
accepted results. No native execution, console connection, CI, application
relink or cache activation occurred. Existing scheduling is the retained control.
