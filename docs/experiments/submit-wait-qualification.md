# PS5 completion-path driver qualification, 2026-10-21

Status: the planned standalone repetitions, both 30-minute soaks, native LLM
and MOSS A/B runs, output readbacks and original-service restoration are
complete. Standalone correctness and MOSS regression pass; the LLM driver-delta
comparison passes, but its CPU-reference NRMSE gate fails identically on both
arms. Tail non-regression is not established. The idle fast path remains opt-in,
default off and unadopted. Completed qualification does not mean every gate passed.

## Scope and pinned artifacts

This experiment changes shared PS5 RADV queue completion handling for Vulkan
clients. Application FFN, matrix/attention shaders, model precision and allocator
policy are unchanged. The upstream active file describes graphics/game work;
that queue was not started by this downstream inference task. Mesa/ACO/NIR stay
at `1ba9874f478657ccf6da72ce55f0260164cc0bd0` (Mesa 26.2.0).

Qualification found a race in the original completion reconstruction before
starting concurrent native stress. A newer CPU submission and GPU marker can
make the first submitted snapshot obsolete, wrapping the reconstructed value
into a false future completion. The actual-function deterministic harness
reproduces five false completions in 24 injected schedules. The separate
`fix/ps5-completion-snapshot` branch rechecks the submitted snapshot. Both fixed
control and fixed-plus-idle candidate pass all 24 schedules and make progress
on the next poll. Earlier idle/pending, concurrent-submit and low-32-bit wrap
models also pass. These are modeled wrap/interleaving checks; the console did
not run through 2^32 submissions or every possible schedule.

The fix is on **both** sides of this comparison. The candidate also returns
cached completion when it already equals the submitted snapshot. Outstanding
work still takes the original marker flush/read path. Ring packets, barriers,
timeouts, resource lifetime rules and shader compiler code are unchanged.
Historical uncorrected candidate timings are not pooled with this series.

| Artifact | SHA256 |
| --- | --- |
| Generic fixed-control RADV archive | `067625939d1433f496e781fcf3f6bde83f6e2cf3c9d2a972921b2e7347d977d4` |
| Generic fixed-plus-idle archive | `352bb02a770a68f4da5d6c834094ca6dc2f653552512cb3784ef4839bd63354a` |
| Standalone v3 control SELF | `c92f06d27ccf4796121c9885608fd431522c8cdb85e0e7c3eac0fea716239ca2` |
| Standalone v3 candidate SELF | `7d5040b8e8ea21a7c2f88abaea78247bfdb5739cbfb6bebab092f923d0fd0368` |
| LLM control SELF | `b3cbffff6957be691b3e037e0a68703a07f7d4e924b0051edb29141eac23bec7` |
| LLM candidate SELF | `7bc50b0a2beb5b1873f28b759c7c0af9ddc3a326ca467e25fc77539391769b09` |
| Original MOSS SELF | `2da5c0851cdebe83225edc054f3daf7e4aecd408d3893a9171eb4ad43a22d92d` |
| MOSS fixed-control SELF | `9c2ad34886302b808147a381bd2e23fbd8c8fb276742867a216ad20ab5dc21dc` |
| MOSS candidate SELF | `da142c69bf7d6c172d7a9e9b2b60783c42a7b4a7085eb6a7d45a2d2106172523` |

Only `winsys_ps5_radv_ps5_winsys.c.o` differs among 704 ELF members, compared
by name and occurrence to account for repeated names. Original MOSS objects
regenerate its SELF byte-identically. Native platform/allocator members are
preserved when replacing this winsys member in MOSS's separate archive.
The public build recipe also regenerated the standalone control and the earlier
LLM control artifact byte-identically. The final LLM artifacts use that public
recipe and an isolated title-root fixture path; the protected MOSS runtime's
permissions were not changed after FTP refused the initial nested location.
See [driver preparation](../../driver/mesa/README.md).

## Standalone repeated measurements

Five independent launch pairs used AB, BA, AB, BA, AB order. Each launch ran
111 integer submissions, 37 blocks of 10,000 completed-fence queries, 28 full
64 MiB copy readbacks, 21 full reference GEMM readbacks, four unsignaled timeout
checks, mixed-size allocation/hole refill and short two-queue concurrent work.
Integer cases use six warmup and 31 warm samples; copy/GEMM cases use two warmup
and five warm samples. Timing excludes recording, allocation, logging, fsync,
CPU reference calculation and query-result retrieval. Details and offline
parser: [standalone qualification](../../benchmarks/vulkan_qualification/README.md).

These are medians of five **per-launch warm medians**, not 155 independent
launches. The fence query figure is a hot-loop per-call equivalent, not the
distribution of individually timed API calls.

| Work | Fixed control | Fixed + idle | Change |
| --- | ---: | ---: | ---: |
| Completed-fence query equivalent | 350.282 ns | 34.8005 ns | -90.065% |
| 4,096 words, one dispatch, submit+wait | 37.125 us | 35.602 us | -4.102% |
| 4,096 words, 32 dependent dispatches | 127.575 us | 126.292 us | -1.006% |
| 1,048,576 words, one dispatch | 144.975 us | 145.056 us | +0.056% |
| 256-square FP32 reference GEMM, GPU | 155.040 us | 154.920 us | -0.077% |
| FP16 multiply/F32 accumulate reference GEMM, GPU | 105.200 us | 105.240 us | +0.038% |
| Packed INT8/I32 reference GEMM, GPU | 92.640 us | 92.560 us | -0.086% |
| 64 MiB copy x512, GPU | 172.246 ms | 173.688 ms | +0.837% |

All integer, copy and GEMM outputs match their exact CPU references. These
simple GEMMs do not measure optimized matrix peak, accelerated integer dot or
BF16. SPIRV-Tools validates all four deployed shader modules; FP16 multiplication
and F32 addition are present in SPIR-V. Final GPU ISA packing/occupancy was not
audited. Long-copy payload rates are about 199.48 and 197.82 GB/s, calculated as
64 MiB x512 divided by measured GPU time. Doubling this estimates read+write
traffic; neither number is a measured DRAM counter or theoretical bandwidth.

Tail latency is retained. Per-launch p95 medians for the three integer cases
are 49.314 -> 42.337 us, 131.103 -> 128.216 us and 150.508 -> 152.673 us.
One 32-dispatch pair has p95 144.654 -> 320.742 us. That candidate launch has
405.417 us wall / 372.360 us GPU and 320.742 us wall / 95.120 us GPU samples;
its control has a 518.960 us wall / 479.320 us GPU maximum. No measured clock
or utilization counter explains these observations. Strict tail non-regression
is **not established**, despite the fence-query improvement.

## Continuous, timeout, timestamp and memory checks

Both 30-minute runs pass and are normally closed with verified owner absence.
Two CPU threads use separate advertised compute queues, buffers, command pools
and fences. Each submission executes 32 dependent 4 MiB integer dispatches;
strided readback occurs every submission and full readback every 256 and at
the end. No allocations occur inside this loop. The underlying graphics ring
serializes submission; this does not establish true ACE asynchronous compute.

| 30-minute stress | Fixed control | Fixed + idle |
| --- | ---: | ---: |
| Queue 0 submissions | 1,168,842 | 1,168,686 |
| Queue 1 submissions | 1,168,026 | 1,167,993 |
| Checked uint32 words | 9,721,425,728 | 9,721,413,632 |
| Errors / pending submissions at end | 0 / 0 | 0 / 0 |
| Device-heap use before/after stress | 12,615,680 / 12,615,680 bytes | 12,615,680 / 12,615,680 bytes |

The last row is a live driver-heap snapshot while base test objects remain
allocated, not peak usage or total physical VRAM. The host heap reports zero
use separately. Mixed allocation testing allocated 24 blocks, removed/refilled
12 holes, verified data and released all blocks. Console Direct total is
12,280,922,112 bytes; the two advertised heap sizes sum to that total and must
not be counted again as additional memory. Budget, free extent, current use
and peak use are different quantities.

Unsignaled fences return VK_TIMEOUT at 0/1/1,000/1,000,000 ns. A real-copy
zero-timeout check is followed by a successful bounded wait before free/readback.
No deliberately invalid PM4, GPU hang, device reset or Unix-force-kill test runs.

Timestamp valid bits are 64 with advertised 10 ns period. Long-copy GPU/CPU
slope ratios across the ten short launches range from 0.992750 to 1.003001.
Timestamp/CPU envelope warnings across all 12 standalone launches: 0.
These are internal consistency checks, not external oscillator calibration.
Full selected measurements: [standalone JSON](submit-wait-qualification-results.json).

## LLM: execution and driver equality pass; CPU-reference gate fails

The native fixture uses llama.cpp `04f7226a2c12c7f382c545a6db5a034266aa53cb`,
stories15M Q4_0, 64 prompt tokens, 32 decode calls and context 128, with two
warmup and five warm GPU rounds per arm. All seven offloadable layers are
placed on GPU; an untimed context observes 55 device-buffer matrix operations
and zero CPU/unknown matrix operations. Timed contexts disable the callback.
KV reset and final position 95 pass. Complete GPU vectors repeat exactly within
each arm and A/B: **7,392,000 compared scalar values**, with all saved values
finite. Raw vectors were read back before normal title closure.

| Exploratory one-process-per-arm result | Fixed control | Fixed + idle |
| --- | ---: | ---: |
| Warm median prefill | 5.142051 ms | 4.865009 ms |
| Prefill tokens/s | 12,446.40 | 13,155.17 |
| Warm median decode, 32 calls | 21.102798 ms | 21.056050 ms |
| Decode tokens/s | 1,516.39 | 1,519.75 |

These tiny-model rates are not production-LLM performance claims or independent
multi-process speedup confidence. Decode includes greedy selection, finite
checks and vector copies; the separate decode-call sums are in the JSON.

Both arms produce the same teacher-forced PS5 CPU-reference errors: maximum
absolute logit error **0.2813683**, normalized RMSE **0.01159915 (1.159915%)**,
cosine **0.99993296**, greedy argmax agreement **31/33**. The predeclared gates
are max absolute <=0.5, NRMSE <=1%, cosine >=0.999. NRMSE **fails**; the gates
were not relaxed and the LLM overall result is **failed**. Exact A/B equality
isolates this from the completion-path change but does not qualify CPU/GPU
numerical equivalence. The pinned CPU Q4_0 trait uses Q8_0 vector-dot input;
that is a possible source of backend numerical differences, not a proven cause
of this measured error. A higher-accuracy reference/kernel investigation belongs
to a separate experiment before claiming model quality qualification.
The trait is in the [pinned upstream CPU source](https://github.com/ggml-org/llama.cpp/blob/04f7226a2c12c7f382c545a6db5a034266aa53cb/ggml/src/ggml-cpu/ggml-cpu.c#L240).

See [runner/method](../../benchmarks/llm_vulkan_qualification/README.md) and
[selected LLM results](submit-wait-llm-results.json). CPU-reference inference
runs on the PS5, not the Windows host.

## MOSS: existing measurements and controlled driver comparison

The request matches the existing optimized MOSS record: 1024x1024, four Euler
steps, CFG 1, flow-shift request 5, sigmas `[1,.910,.717,.024,0]`, seed 20261020,
the same prompt and rank-144 NSFW/Turbo adapter composition. The retained app
uses F16 storage with F32 accumulation and a 10 GiB owned Direct pool. WAI/SDXL,
ControlNet and the historical 117.600-second 20-step result are not controls.

| Generation seconds | Existing MOSS record | Fixed control | Fixed + idle |
| --- | ---: | ---: | ---: |
| Initial generation including model load | Not pooled | 110.337461 | 110.437333 |
| Existing first / repeated warm-model record | 45.415880 / 44.839066 | Not pooled | Not pooled |
| Five warm samples, median | Single existing repeat: 44.839066 | 44.851573 | 44.839260 |

Fixed-control warm samples: **44.850163, 44.832048, 44.852083, 44.860240, 44.851573** seconds.
Candidate warm samples: **44.836853, 44.839260, 44.854424, 44.839538, 44.822431** seconds.
Candidate median versus fixed control: **-0.027453% time**;
versus the existing 44.839066-second repeat: **+0.000433% time**.
The historical effective request matches; historical artifact identity and
identical process/cache history are not proved, so that cross-session change
is not attributed solely to the driver. The new A/B preserves application
objects and changes only winsys. There is one process per arm and five warm
samples, so performance conclusions remain exploratory.
No practically meaningful MOSS speedup is established by these measurements.

All six paired images (initial plus five warm) have identical lossless scanlines
and PNG bytes: **True**. Repeats within each arm are
also identical. The candidate matches the historical repeat image:
**True**.
All original 14, Turbo three, upload, 16 fusion and 20 extra kernel readbacks
pass at admission. Every generation has 672 Q4/F32 recordings, zero Q4/F16 or
invalid accumulations, 504 applied and zero skipped LoRA tensors, four finite
DiT outputs, finite VAE output, zero nonfinite values and no fault retention.
The engine rotated at its existing 16 MiB limit during the candidate run. Its
retained previous segment and tail were captured in full with exact owner,
file-identity and permission-restoration checks. The previous segment starts
with the exact saved startup capture; the contiguous result contains all six
generation records, whose times agree with API receipts within 10 microseconds.

| Owned pool after final warm generation | Fixed control | Fixed + idle |
| --- | ---: | ---: |
| Reserved bytes | 10,737,418,240 | 10,737,418,240 |
| Current used bytes | 4,849,205,248 | 4,849,205,248 |
| Peak used bytes | 6,208,110,592 | 6,208,110,592 |
| Current free bytes | 5,888,212,992 | 5,888,212,992 |
| Warm current-use range, bytes | 0 | 0 |

CPU text-weight shared Direct live bytes are zero after every generation.
Owned-pool figures are not a physical VRAM counter; process CPU peak and
mapped Direct memory overlap and must not be added. This short repeat does
not prove lifetime leak freedom. See [MOSS method](../../benchmarks/moss_driver_qualification/README.md),
[selected A/B results](submit-wait-moss-results.json) and
[existing-record comparison](submit-wait-existing-moss-results.json).

## Adoption, restoration and remaining scope

The completion-snapshot correctness fix and idle speed path remain separate
branches. The optional speed path remains **default off / not adopted**:
the LLM CPU-reference gate fails and strict tail-latency non-regression is not
established. A completed test is not automatically an accepted improvement.
No whole-inference speedup is extrapolated from a tenfold fence-query reduction.

The candidate title was normally closed. The exact original MOSS SELF was
restored, read back in full and matched to its original SHA256. All original
numerical admission gates pass after restoration. Fresh authenticated native
and gateway health checks match the actual owner identities, report ready,
zero running/queued jobs and no fault retention. The original service mode and
settings are retained. The restored process is in its initial lazy-load state:
`model_loaded=false` and health `gpu_verified=false`; the first generation will
load model weights again. Startup GPU numerical admission has passed. See [restoration checks](submit-wait-restoration-results.json).

These bounded tests do not establish full Vulkan CTS, every PS5 revision or
firmware, production-size LLMs, long KV contexts, multiple consoles or lifetime
stability. Other catalog branches remain plans unless their own implementations
and evidence say otherwise. No ACE, BF16, ROCm/HIP or display-driver improvement
is claimed by this experiment. Raw prompts, images, logs, model weights,
credentials and credential hashes stay private; only source and selected
measurements enter Git. GitHub Actions remains disabled, with zero workflow runs verified before
publication. No CI was invoked; all builds and tests were manual.
