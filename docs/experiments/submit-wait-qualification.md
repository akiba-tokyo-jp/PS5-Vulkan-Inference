# PS5 completion-path driver qualification, 2026-10-21

Status: the five independent standalone A/B pairs and the 30-minute control
soak have completed. The candidate soak is running; LLM and image regression
are prepared but not yet executed. This status must be replaced by measured
results before the qualification is called complete. The fast path remains
opt-in and is not admitted as a production-wide inference improvement.

## Scope and comparison

This experiment changes shared PS5 RADV queue completion handling. It does not
change an application's FFN, matrix/attention kernels, precision, model or
memory policy. Mesa/ACO/NIR are pinned at
`1ba9874f478657ccf6da72ce55f0260164cc0bd0` (Mesa 26.2.0).

Qualification found a race in the original completion reconstruction before
starting concurrent native stress. A newer submission and marker can make the
first submitted snapshot obsolete, wrapping the reconstructed completion.
The deterministic actual-function harness reproduces five false completions
in 24 injected schedules. The separate `fix/ps5-completion-snapshot` branch
rechecks that snapshot. Both fixed control and fixed-plus-idle candidate pass
all 24 cases and make progress on the next poll. The earlier idle/pending,
concurrent-submit and low-32-bit wrap model also passes for both fixed variants.
This is modeled wrap/interleaving coverage, not a claim that the console ran
through 2^32 submissions or every possible race.

The new comparison uses this fix on **both** sides. The candidate additionally
returns cached completion when it already equals the submitted snapshot.
Uncorrected historical timings are not pooled with this series. Ring packets,
barriers, timeouts, memory lifetime rules and shader compiler code are unchanged.

The fixed-control archive SHA256 is
`067625939d1433f496e781fcf3f6bde83f6e2cf3c9d2a972921b2e7347d977d4`;
the fixed candidate is
`352bb02a770a68f4da5d6c834094ca6dc2f653552512cb3784ef4839bd63354a`.
Only `winsys_ps5_radv_ps5_winsys.c.o` differs among 704 ELF members. See
[driver preparation](../../driver/mesa/README.md) and
[native qualification](../../benchmarks/vulkan_qualification/README.md).

## Standalone repeated measurements

Five pairs used AB, BA, AB, BA, AB order, with a separately launched native
title for every arm. Each launch performed 111 validated integer submissions,
37 blocks of 10,000 completed-fence queries, 28 full 64 MiB copy readbacks,
21 exact reference GEMM readbacks, four unsignaled timeout checks, a mixed-size
allocation/hole-refill check and a short two-queue concurrent run. Six warmup
and 31 warm samples per integer case were kept separate. GEMM/copy cases used
two warmup and five warm samples. Timed regions exclude command recording,
logging, fsync, allocation, reference calculation and query-result fetch.

The values below are medians of the five **per-launch** warm medians, not 155
independent launches. A completed-fence number is a hot-loop per-call equivalent,
not the measured distribution of individually timed API calls.

| Work | Fixed control | Fixed + idle fast path | Change |
| --- | ---: | ---: | ---: |
| Completed fence query equivalent | 350.282 ns | 34.8005 ns | -90.065% |
| 4,096 words, one dispatch, submit+wait | 37.125 us | 35.602 us | -4.102% |
| 4,096 words, 32 dependent dispatches | 127.575 us | 126.292 us | -1.006% |
| 1,048,576 words, one dispatch | 144.975 us | 145.056 us | +0.056% |

All integer, copy and GEMM readbacks in these ten launches match their expected
values. The GEMMs are simple 256-square FP32, FP16-multiply/F32-accumulate and
packed INT8/I32 reference kernels. They do not measure optimized matrix peak
performance or accelerated integer dot. Shader modules were independently
validated with SPIRV-Tools and matched the deployed module bytes. The FP16
module contains Float16 multiplication and Float32 addition; final GPU ISA
packing/occupancy was not audited in this completion-path experiment.

Tail latency is retained, not discarded as an outlier. Per-launch p95 medians
are 49.314 -> 42.337 us, 131.103 -> 128.216 us and 150.508 -> 152.673 us for the
three cases. One 32-dispatch pair has p95 144.654 -> 320.742 us. That candidate
launch includes 405.417 us wall / 372.360 us GPU and 320.742 us wall / 95.120 us
GPU samples. The paired control also has a 518.960 us wall / 479.320 us GPU
maximum. These observations do not identify a cause or prove tail non-regression;
there is no measured GPU clock/utilization counter to explain them. Do not
claim a strict latency guarantee from the median fence-query reduction.

## Continuous, timeout, timestamp and memory checks

The continuous test uses two independent CPU submission threads and advertised
compute queues, each with its own buffer, command pool and fence. It records
32 dependent 4 MiB integer dispatches per submission, strided readback every
submission, full readback every 256 and at the end. No GPU allocations occur
inside the loop. This exercises concurrent queue API use over the existing
graphics-ring implementation; it does not establish true asynchronous ACE use.

Control 30-minute result: passed. Candidate 30-minute result: pending.
Full submission/check counts and final memory accounting will be inserted from
the captured logs after both runs finish.

Unsignaled fences return VK_TIMEOUT at 0/1/1,000/1,000,000 ns in the completed
runs. A zero-timeout check after a real ordered copy is followed by a successful
bounded fence wait before readback/free. No invalid PM4, deliberate GPU hang,
device reset or Unix-force-kill test is performed.

GPU timestamp valid bits are 64 and advertised period is 10 ns on this queue.
The copy test compares long spans and slope against CPU monotonic time. These
are internal consistency checks, not independent external oscillator calibration.
Report payload copy bandwidth separately from estimated read+write traffic;
neither is a hardware DRAM counter. Preserve all heap budget/usage snapshots:
zero host-heap usage does not imply zero usage on the separate device heap.
Pool capacity, current use, peak use and largest/free extent are distinct.

## Application regression gates

LLM: pending. The isolated fixture uses pinned llama.cpp
`04f7226a2c12c7f382c545a6db5a034266aa53cb`, public stories15M Q4_0 weights,
64 prompt / 32 decode tokens and context 128. It requires full layer offload,
observed device-buffer matrix placement, exact complete A/B logit readbacks,
KV reset/reuse and a teacher-forced PS5 CPU reference. Timed runs exclude the
placement-observation callback. See [runner and comparison](../../benchmarks/llm_vulkan_qualification/README.md).

MOSS: pending. The original SELF was regenerated byte-identically, SHA256
`2da5c0851cdebe83225edc054f3daf7e4aecd408d3893a9171eb4ad43a22d92d`.
The A/B variants preserve all original application objects, native platform,
10 GiB Direct allocator, 24 initialization slots and six runtime providers,
replacing only the winsys object. They will run the same 1024-square four-step
Euler/CFG1 fixture with one initial and five warm images per side, checking
all original admission gates, actual F32 accumulation, adapter counts, finite
GPU outputs, pool state and lossless image equality. This is not the historical
117.600-second WAI/SDXL/ControlNet/20-step workload. See
[external application comparison](../../benchmarks/moss_driver_qualification/README.md).

The public native build recipe regenerated the standalone control SELF and LLM
control SELF byte-identically to their prepared artifacts. Manual host builds,
source/ELF/member checks and console runs are separate evidence. Source and
sanitized measurements may be committed; raw logs, prompts, images, model
weights, connection details, credentials and their hashes must remain private.

## Adoption, restoration and remaining scope

The snapshot fix is separate from the optional speed path. Full Vulkan CTS,
all PS5 firmware/hardware revisions, multi-console execution, production-size
LLMs, long KV contexts and lifetime stability are not implied by these bounded
tests. No inference speedup is extrapolated from the fence hot loop. Retain
the opt-in archive and default-off status until application and tail-latency
acceptance is explicitly met; record an inconclusive or failed gate as such.

After the final application test, normally close the candidate and restore the
exact original MOSS SELF. Re-run its original numerical admission gates and
verify native/gateway readiness, actual owner identity, no fault retention and
zero queued/running jobs. The restoration result is pending. GitHub Actions
remains disabled and its run count was checked as zero; no CI is used.
