# Downstream completion-driver qualification

These measurements belong to PS5 Vulkan Inference, an unofficial derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). They are separate
from the original author's graphics/CTS work. Source provenance and authorship
are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Outcome and acceptance

The planned minimal repetitions, both 30-minute soaks, native small-LLM and
MOSS A/B runs, complete output retrieval, and original-service restoration were
executed. Minimal correctness and MOSS regression passed. GPU LLM A/B equality
passed, but CPU-reference NRMSE failed identically on both arms. Strict tail
non-regression is not established. **The optional idle speed path is default
off and unadopted; no practical MOSS speedup was established.**

The original MOSS was restored and idle after the tests. This report describes
bounded artifacts on the tested console, not full CTS, every PS5 revision,
production-size models, long contexts, or lifetime stability.

## Source and isolation

The implementation source snapshot is
`b52300a7995c40eed5763409673c8c4a024a204f` on
`experiment/ai-submit-wait-qualification`. The separate correctness branch is
`fix/ps5-completion-snapshot`. Main publishes this report and selected JSON;
it does not merge experimental driver implementation.

Mesa/NIR/ACO remain pinned at `1ba9874f478657ccf6da72ce55f0260164cc0bd0`
(26.2.0). Both arms contain the submitted-snapshot recheck. Only the candidate
adds the cached-idle return. ACO/NIR, shader math, ring packets, barriers,
timeouts, native allocator members, and application objects remain unchanged.
Historical uncorrected timings are not pooled with this corrected series.

The deterministic actual-function harness reproduces five false completions in
24 original schedules; both fixed variants pass all 24 and make progress on
the next poll. This models wrap/interleavings without deliberately faulting the
console or executing 2^32 submissions. See [the fix](../driver_completion_snapshot_fix.md).

### Artifact identity

| Artifact | SHA256 |
| --- | --- |
| Fixed-control generic archive | `067625939d1433f496e781fcf3f6bde83f6e2cf3c9d2a972921b2e7347d977d4` |
| Fixed-plus-idle generic archive | `352bb02a770a68f4da5d6c834094ca6dc2f653552512cb3784ef4839bd63354a` |
| Standalone control SELF | `c92f06d27ccf4796121c9885608fd431522c8cdb85e0e7c3eac0fea716239ca2` |
| Standalone candidate SELF | `7d5040b8e8ea21a7c2f88abaea78247bfdb5739cbfb6bebab092f923d0fd0368` |
| LLM control SELF | `b3cbffff6957be691b3e037e0a68703a07f7d4e924b0051edb29141eac23bec7` |
| LLM candidate SELF | `7bc50b0a2beb5b1873f28b759c7c0af9ddc3a326ca467e25fc77539391769b09` |
| Original MOSS SELF | `2da5c0851cdebe83225edc054f3daf7e4aecd408d3893a9171eb4ad43a22d92d` |
| MOSS control SELF | `9c2ad34886302b808147a381bd2e23fbd8c8fb276742867a216ad20ab5dc21dc` |
| MOSS candidate SELF | `da142c69bf7d6c172d7a9e9b2b60783c42a7b4a7085eb6a7d45a2d2106172523` |

Only `winsys_ps5_radv_ps5_winsys.c.o` differs among 704 ELF members, compared by
name and occurrence. MOSS's original SELF was reproduced byte-identically; its
platform/allocator objects, six runtime providers, and 24 initializers were
preserved. The public recipe reproduced standalone and earlier LLM control
artifacts byte-identically. Final LLM builds use the isolated title-root fixture;
the protected MOSS runtime permissions were kept intact.

## Minimal repeated A/B

Five independent launch pairs used AB, BA, AB, BA, AB order. Each arm ran 111
integer submissions, 37 blocks of 10,000 completed-fence queries, 28 full 64 MiB
copy readbacks, 21 full reference GEMM readbacks, four unsignaled timeout cases,
mixed allocation/hole refill, and short concurrent two-queue work.

Integer cases have six warmups and 31 warm samples. Copy/GEMM have two warmups
and five warm samples per case. Timing excludes recording, allocation, logging,
fsync, CPU references, and query retrieval. The following are medians of five
per-launch warm medians, not 155 independent launches. The fence figure is a
hot-loop per-call equivalent, not individually timed-call latency.

| Work | Fixed control | Fixed plus idle | Time change |
| --- | ---: | ---: | ---: |
| Completed-fence query equivalent | 350.282 ns | 34.8005 ns | -90.065% |
| 4,096 words / 1 dispatch | 37.125 us | 35.602 us | -4.102% |
| 4,096 words / 32 dependent dispatches | 127.575 us | 126.292 us | -1.006% |
| 1,048,576 words / 1 dispatch | 144.975 us | 145.056 us | +0.056% |
| FP32 reference GEMM GPU | 155.040 us | 154.920 us | -0.077% |
| FP16 multiply/F32 accumulate GPU | 105.200 us | 105.240 us | +0.038% |
| Packed INT8/I32 reference GEMM GPU | 92.640 us | 92.560 us | -0.086% |
| 64 MiB copy x512 GPU | 172.246 ms | 173.688 ms | +0.837% |

All integer/copy/GEMM outputs match their exact references. The simple
256-square GEMMs do not measure optimized matrix peak or accelerated integer
dot. Four deployed SPIR-V modules passed validation; the FP16 module contains
half multiplication and float addition. Final GPU ISA packing/occupancy was
not audited. Copy payload rates are about 199.48/197.82 GB/s from defined bytes
divided by GPU time; doubled read+write estimates are not actual DRAM counters.

Per-launch p95 medians are 49.314 -> 42.337 us, 131.103 -> 128.216 us, and
150.508 -> 152.673 us for the three integer cases. One 32-dispatch pair has
p95 144.654 -> 320.742 us. That candidate includes 405.417 us wall / 372.360 us
GPU and 320.742 us wall / 95.120 us GPU samples; its control includes a
518.960 us wall / 479.320 us GPU maximum. They are retained; no measured
clock/utilization counter proves their cause or strict tail non-regression.

## Continuous work, timeouts, timestamps, and memory

Each 30-minute run uses two CPU producers with separate queues, buffers,
command pools, and fences. Each submission executes 32 dependent 4 MiB integer
dispatches. Readback is strided every submission, complete every 256 and at
the end. The loop allocates no GPU resources. The underlying graphics ring
serializes work; this does not prove independent asynchronous Compute.

| Arm | Queue 0 submissions | Queue 1 submissions | Checked uint32 words | Errors / pending |
| --- | ---: | ---: | ---: | ---: |
| Fixed control | 1,168,842 | 1,168,026 | 9,721,425,728 | 0 / 0 |
| Fixed plus idle | 1,168,686 | 1,167,993 | 9,721,413,632 | 0 / 0 |

Both runs passed and were normally closed with owner absence verified. Device
heap use before/after stress is 12,615,680/12,615,680 bytes for each arm while
base objects remain alive; host heap use is separately zero. This is not peak
physical VRAM. Direct total is 12,280,922,112 bytes and the two heap sizes sum
to it. The mixed-allocation case checked 24 blocks and 12 refilled holes.

Unsignaled fences return VK_TIMEOUT at 0/1/1,000/1,000,000 ns. Real-copy
zero-timeout checks are followed by successful bounded waits before readback/free.
No deliberate invalid PM4, hang, reset, or Unix force-kill test was run.

The tested queue reports 64 valid timestamp bits and 10 ns period. Long-copy
GPU/CPU slope ratios span 0.992750-1.003001; all 12 standalone launches have
zero CPU-envelope warnings. These are internal consistency checks, not an
independent oscillator calibration. Full selected values are in
[the standalone JSON](submit-wait-qualification-results.json).

## Native LLM result

The pinned llama.cpp fixture uses stories15M Q4_0, 64 prompt tokens, 32 decode
calls, context 128, two warmups, and five warm GPU rounds per arm. All seven
offloadable layers are on GPU; an untimed placement context observes 55 GPU
matrix operations and zero CPU/unknown matrix operations. Timed contexts have
the callback disabled. KV reset/final position 95 pass.

All saved values are finite. Complete GPU repetitions and A/B vectors agree:
7,392,000 scalar values were compared. CPU reference inference runs on the PS5
with teacher-forced identical input contexts; Windows performs offline comparison.

| Exploratory metric | Fixed control | Fixed plus idle |
| --- | ---: | ---: |
| Warm median prefill | 5.142051 ms | 4.865009 ms |
| Prefill tokens/s | 12,446.40 | 13,155.17 |
| Warm median 32-call decode | 21.102798 ms | 21.056050 ms |
| Decode tokens/s | 1,516.39 | 1,519.75 |

These are one-process-per-arm tiny-model observations, not production-model
performance confidence. Decode includes sampling/finite checks/vector copies;
separate decode-call sums are retained in the JSON.

Both arms have maximum absolute logit error 0.2813683, NRMSE 0.01159915
(1.159915%), cosine 0.99993296, and greedy argmax agreement 31/33 against CPU.
Predeclared limits are absolute <=0.5, NRMSE <=1%, cosine >=0.999. NRMSE fails;
the LLM overall gate remains failed. Exact driver equality does not prove
CPU/GPU numerical equivalence. The pinned CPU Q4_0 trait uses Q8_0 vector-dot
input, a possible backend-difference mechanism rather than a proven error cause.
See the [runner guide](../../benchmarks/llm_vulkan_qualification/README.md) and
[unchanged selected LLM JSON](submit-wait-llm-results.json).

## MOSS and the existing measured baseline

Hold the application/shaders and 1024x1024 four-step Euler/CFG1 fixture fixed:
flow-shift request 5, sigmas `[1,.910,.717,.024,0]`, seed 20261020, same private
prompt, rank-144 NSFW/Turbo adapter composition, F16 storage, F32 accumulation,
and 10 GiB owned Direct pool. WAI/SDXL 117.600 s is a different workload.

| Generation seconds | Existing MOSS | Fixed control | Fixed plus idle |
| --- | ---: | ---: | ---: |
| Initial including model load | Separate historical cache state | 110.337461 | 110.437333 |
| Historical first / repeat | 45.415880 / 44.839066 | Separate series | Separate series |
| Five warm samples, median | Single repeat: 44.839066 | 44.851573 | 44.839260 |

Control warm seconds: 44.850163, 44.832048, 44.852083, 44.860240, 44.851573.

Candidate warm seconds: 44.836853, 44.839260, 44.854424, 44.839538, 44.822431.

Candidate time change versus fixed control is -0.027453%; versus the
existing matched repeat it is +0.000433%. The historical request and
image match, but identical native artifact/process/cache history is not proved.
Do not assign that cross-session difference solely to the driver. The new
controlled pair isolates winsys but has only one process per arm.

All six paired PNGs are byte/scanline-identical and repeats within each arm
agree, as do the matched historical images. Original 14, Turbo three, upload,
16 fusion, and 20 additional kernel admission readbacks pass. Every generation
has 672 Q4/F32 recordings, zero Q4/F16/invalid/nonfinite values, 504 applied and
zero skipped LoRA tensors, four finite DiT outputs and finite VAE output.

The candidate engine log reached its existing 16 MiB rotation boundary. The
retained previous segment and tail were captured with owner, file-identity,
size/mtime, and permission-restoration checks. The earlier segment begins with
the saved startup bytes; the contiguous record has all six generation results
matching API times within 10 microseconds. Tail-only capture was rejected.

| Owned pool after final warm generation | Both arms |
| --- | ---: |
| Reserved bytes | 10,737,418,240 |
| Current used bytes | 4,849,205,248 |
| Peak used bytes | 6,208,110,592 |
| Current free bytes | 5,888,212,992 |
| Warm current-use range, bytes | 0 |

CPU text-weight shared Direct live bytes are zero after each generation.
Owned-pool metrics are not physical VRAM counters; CPU RSS and mapped Direct
memory overlap and are not additive. Short stable use does not prove lifetime
leak freedom. See [MOSS method](../../benchmarks/moss_driver_qualification/README.md),
[A/B JSON](submit-wait-moss-results.json), and
[existing-record comparison](submit-wait-existing-moss-results.json).

## Restoration, publication, and limits

The candidate was ordinarily closed and the exact original MOSS SELF restored
and read back in full. Original numerical admission passed. Actual native and
gateway owner identities matched, services reported ready, jobs were zero, and
fault retention was false. The restored process is initially lazy-loaded:
`model_loaded=false`, health `gpu_verified=false`; its next generation loads
weights. This is distinct from the passed startup GPU admission checks. See
[restoration JSON](submit-wait-restoration-results.json).

The speed path remains unadopted after the LLM reference failure and unresolved
tail acceptance. Separate correctness and speed branches are retained. Other
catalog proposals are not implemented by this result. No BF16, true ACE overlap,
ROCm/HIP, CUDA compatibility, display-driver improvement, full CTS, large-model,
long-context, multi-console, or lifetime claim is made.

GitHub Actions remained disabled and workflow runs were zero at publication;
all builds/checks were manual. This English documentation rewrite makes no new
console measurements. Raw logs/prompts/images, credentials and their hashes,
endpoints, weights, and binaries remain private. Selected JSON is copied from
the qualification source without changing its measurement values.
