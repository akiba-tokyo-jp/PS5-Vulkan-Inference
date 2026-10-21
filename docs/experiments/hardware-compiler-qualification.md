# PS5 shared compiler optimization qualification

This report records implementation following the [hardware research priorities](../ps5_gpu_hardware_optimization.md).
PS5 Vulkan Inference is an unofficial derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan); the native port,
Mesa foundation, and earlier observations remain credited to upstream.
These are bounded downstream measurements, not desktop-RDNA assumptions.

## Outcome and source branches

Two independent native compute compiler improvements were implemented and tested:
select packed-half operands before redundant widening (H1), and revisit late
loop-invariant addressing after descriptor lowering (the shared-compiler arm of
H3). Both retain F32 accumulation and the existing PS5 instruction restrictions.
They are opt-in, default off, and **not adopted into the production driver**.
The unchanged small LLM still fails its CPU-reference NRMSE limit. Useful
synthetic kernel results do not establish a useful inference speedup.

| Branch | Concrete change / decision |
| --- | --- |
| [experiment/hw-validation](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-validation) | Minimal executable-ISA/resource capture, full references, native half-encoding diagnostic, cache isolation, offline paired comparison |
| [experiment/hw-mixed-fma](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-mixed-fma) | H1: guarded NIR half-select transform; existing ACO emits `v_fma_mix_f32` |
| [experiment/hw-q4-loads](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-q4-loads) | H3 compiler arm: guarded conservative late LICM; no GGML block/layout change |
| [experiment/hw-combined](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-combined) | Owner-requested H1 then H3 combination, with a separately matched longer-batch control and application tests |
| [experiment/hw-wave-resources](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-wave-resources) | H2: measured wave/local-size sweep; global wave override withdrawn because the faster choice reverses with shape |
| [experiment/hw-coherency-ranges](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-coherency-ranges) | H4: preserve visibility/lifetime; critical-path benefit for shortening/removing cache operations not established |
| [experiment/hw-pipeline-cache](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-pipeline-cache) | H5: compiler-test cache isolation implemented; persistent-cache acceleration deferred under MOSS's explicit disable policy |

`main` integrates the selectable shared-driver implementation, this report and
selected evidence. Independent implementations/controls remain on the linked branches; the existence of a branch does not mean its runtime policy is
enabled. H1 and H3 have independent results. At the owner's subsequent request,
a separate combined branch and longer-batch comparison were added; its results
are recorded separately below. CI and GitHub Actions were not started.

## Pinned comparison and operational boundary

Mesa/RADV/NIR/ACO: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`, 26.2.0. Public
SDK qualification pin: `b83202be73e930050e00de0f1b4d9ec46c0391bf`. The common
control includes the separate completion snapshot correctness prerequisite;
the earlier idle-completion speed path remains off. A diagnostic query-only
patch exposes actual executable bytes through the existing pipeline executable
API. Both standalone performance arms contain it, with capture pipelines
separate from timing pipelines.

Only `radv_shader.c.o` differs between each compiler candidate and its common
control; all 704 archive member occurrences were compared. Vendor checkouts
were not edited. Selected [archive/SELF digests](hardware-build-results.json)
identify the exact artifacts. Selected-member builds use the pinned native compile database.
MOSS is relinked with its original application objects and native allocator/
physical-device/platform members, replacing only the matching shader member.
It does not receive the entire generic archive or an application kernel change.

Both compiler arms use identical SPIR-V, specialization, input generator,
precision, barriers, queue policy, and disabled persistent caches. Before any
cache-enabled release, assign and verify a distinct driver/compiler build/cache
identity. These single-member experimental archives are not cache-compatible
production releases. The diagnostic inventory before the repeated series is
kept separate and is not pooled into its timing statistics.

Native runs used a single identified title, idle/owner observation, one-use
PID permit, bounded work, full readback, and durable private logs. Every
standalone title was closed through the normal OS service before replacement.
No overlapping GPU titles, deliberate fault, invalid PM4, firmware change,
force termination, manual GPU release/reset, or ambiguous automatic retry was
used. The saved original application and settings were preserved.

## Compiler changes and generated instructions

H1 requires a scalar 32-bit select whose two operands are single-use F16-to-F32
conversions with identical floating-point controls. It selects the half bits
first and performs one controlled conversion. It is native compute-only,
requires 16-bit ALU support, and is disabled without
`RADV_PS5_EXPERIMENT_FP16_SELECT=1`. This enables an existing, supported ACO
mixed-FMA pattern; it adds no advertised dot/matrix unit or relaxed precision.

In the mixed-input matrix fixture, final code changes from four half-to-single
conversions plus F32 FMA to one mixed F32 FMA with half operands. Static code
shrinks from 348 to 336 bytes and 65 to 62 instructions. The synthetic nibble
fixture removes two half conversions, with code 348 to 344 bytes and 67 to 65
instructions. For the added numeric shader, 184 bytes/32 instructions become
172 bytes/29 instructions in both wave sizes. No dot, WMMA, MFMA, scratch load,
or scratch store appears in the captured code. Actual native results establish
the tested mixed-FMA path; the host decoder's `gfx1030` profile alone would not.

H3 reruns existing Mesa LICM after late descriptor/address lowering. Pure ALU
may move; a read-only scalar-memory intrinsic additionally requires existing
can-reorder checks and either exit dominance or explicit `ACCESS_CAN_SPECULATE`.
Volatile, writable, non-SMEM and unsupported speculative loads are excluded.
It is disabled without `RADV_PS5_EXPERIMENT_LATE_LICM=1`. In this fixture the
observed ISA change includes an invariant vector multiply moved outside the inner loop;
descriptor SMEM loads remain in the loop. Static code size/count stays 348
bytes/65 instructions for the mixed fixture. Do not describe this as a measured
vector-load, GGML Q4_0, or accelerated integer-dot implementation.

Allocated VGPRs, LDS, scratch and spill counts do not grow in the captured
cases. These are compiler resource statistics, not physical occupancy,
GPU-busy, clock, temperature or DRAM counters.

## Native correctness and resource observations

- Runtime subgroup-size range: 32 through 64; required compute subgroup sizes
  supported; executable properties verify the actual requested size.
- Reported compute LDS limit: 65,536 bytes. This is an API limit, not a measured
  LDS throughput or evidence of a new LDS optimization.
- Packed signed/unsigned 4x8 integer-dot acceleration properties: false.
- Reported F16/F32 denorm-preserve, flush-to-zero, and signed-zero/Inf/NaN
  preservation capabilities: true. The new diagnostic tests default shader
  modes, not every explicit float-control mode or all operand combinations.
- Each compiler timing series completed five alternating AB/BA launch pairs,
  68,894,800 fully checked matrix scalar outputs, plus the inherited full-copy,
  integer/GEMM, fence and concurrent-submit fixture. All passed.
- A further control/H1/H3 launch each checked 1,048,576 mixed-FMA outputs over
  all half encodings, eight multiplier/addend patterns, and both wave sizes.
  Each includes 32,736 selected-half-subnormal cases, 32,740 NaN-class cases,
  28 infinity cases, and 63,504 signed-zero cases. Finite/infinite/zero results
  are bit-exact against the CPU reference; NaN classification is required,
  payload equality excluded. All passed. This is not exhaustive pairwise FMA.
- The actual NIR H1 host test passed six structural/control/exclusion cases
  and 131,072 selected-half widenings. The H3 host test passed pure-ALU movement,
  non-dominating-load retention, permitted speculation, volatile/writable
  exclusion and idempotence. The numeric fixture's actual reference passed
  4,194,304 comparisons with host `fmaf`. Host checks are not console execution.

The [selected numeric record](hardware-numeric-results.json) retains coverage,
wave modes, classification counts, ISA/resource summaries and the stated limits.

## Repeated kernel timing

The timing-only fixture uses the unchanged simple reference matrix shader:
FP16 input/F32 FMA accumulation, or synthetic signed nibbles with fixed scale
and F32 accumulation. It is not a tuned GEMM or actual GGML Q4_0 kernel. Edge
sizes 31/33 check tails; 128/256 are timed at local sizes 64/128/256 and waves
32/64. Each launch discards two warmups and measures five batches of 16
dispatches per shape, with complete output checks after every batch.

The following primary 256x256 values use local size 64. Times are medians of
five per-launch warm medians. Percent changes use the geometric mean of the
five paired candidate/control median ratios, so they need not equal the ratio
of the displayed aggregate medians. Negative means less time.

| Candidate / input | Wave | Control us | Candidate us | Paired change | 95% interval |
| --- | --- | --- | --- | --- | --- |
| H1 / half input | 32 | 100.8425 | 88.7500 | -12.071% | [-12.372%, -11.768%] |
| H1 / half input | 64 | 83.4125 | 71.4925 | -14.233% | [-14.481%, -13.985%] |
| H1 / synthetic nibble | 32 | 104.8225 | 98.7625 | -5.841% | [-6.243%, -5.437%] |
| H1 / synthetic nibble | 64 | 89.3225 | 81.5475 | -8.678% | [-9.054%, -8.301%] |
| H3 / half input | 32 | 101.0300 | 93.0675 | -7.648% | [-7.922%, -7.374%] |
| H3 / half input | 64 | 83.3025 | 73.1700 | -12.147% | [-12.718%, -11.573%] |
| H3 / synthetic nibble | 32 | 104.7225 | 95.4750 | -8.830% | [-9.243%, -8.415%] |
| H3 / synthetic nibble | 64 | 89.2025 | 75.3075 | -15.649% | [-15.980%, -15.317%] |

Across all local sizes at 256x256, H1 half-input time improves 10.80-14.23%,
H1 synthetic-nibble time 4.33-8.96%, H3 half-input time 7.65-12.39%, and H3
synthetic-nibble time 8.83-15.88%. Smaller 128x128 gains are weaker; several
H1 nibble intervals include zero. Do not add the two independent candidates'
percentages or infer a combined speedup.

Intervals use Student t on five paired log ratios (four degrees of freedom),
without multiplicity correction. Thermal/clock drift and tail behavior are
not eliminated by that calculation. GPU timestamps are read after a successful
fence with 64-bit masking/period conversion and checked against CPU wall time.
The runtime reports 64 valid bits and a 10 ns period; this is not external
10 ns timing accuracy. Primary 256x256 batches exceed 1 ms. The 128x128 batches
are shorter than that target and are secondary evidence. No independent clock
calibration, hardware utilization or instruction throughput peak is claimed.
See [H1 selected paired results](hardware-fma-results.json) and
[H3 selected paired results](hardware-licm-results.json).

## Wave policy and deferred runtime changes

The common FP16 control at local size 64 takes 15.505 us in Wave32 versus
16.780 us in Wave64 for 128x128. For 256x256, Wave64's 83.4125 us beats Wave32's
100.8425 us. Therefore a global wave override is not selected. The runtime
dimension comes from push constants; it is not known from this pipeline's
compile-time specialization. No LDS/tile/application shader change is hidden
in these comparisons.

Required visibility/barrier/cache handling remains intact. The earlier MOSS
submit-call scope of 0.033984 s/47.777175 s is only about 0.0711% and does not
justify a risky cache-flush removal. Current critical-path copy/cache cost is
unmeasured. MOSS explicitly disables persistent shader caches; a disk cache
cannot speed its already resident warm pipelines. H4/H5 retain their original
policy pending measured benefit, with follow-up/withdrawal conditions on their
individual branches.

## LLM application regression

The pinned small `stories15M-q4_0.gguf` regression uses the same llama.cpp
`04f7226a2c12c7f382c545a6db5a034266aa53cb`, 64-token prefill, 32-token decode,
128-token context, two warmups and five warm repeats. All matrix work is
observed on GPU; CPU-reference logits use teacher-forced identical contexts.
Each candidate matches all 7,392,000 compared GPU scalars and greedy tokens
exactly. All saved values are finite and repeat/KV checks pass.
CPU-reference greedy argmax agrees at 31 of 33 positions; maximum absolute
logit error is 0.2813683 and cosine similarity 0.99993296. Exact GPU A/B equality
does not imply exact CPU-reference agreement.

| Arm | Prefill tokens/s | Decode tokens/s | CPU-reference NRMSE |
| --- | --- | --- | --- |
| Common control | 12,996.644 | 1,513.178 | 1.159915% |
| H1 | 13,118.192 | 1,488.814 | 1.159915% |
| H3 | 13,138.921 | 1,496.681 | 1.159915% |

This is one launch per arm and a tiny model, not a production throughput claim.
It shows no established LLM speedup and retains the pre-existing failed 1%
NRMSE gate without changing its threshold. These results leave full-model quality/default-activation acceptance open.
They do not veto integration of a standalone driver improvement whose GPU
delta is exact and whose tested generic work has no established regression. Production models, longer
prefill/decode/context, quality and tail/stability qualification remain open.
See [H1 LLM results](hardware-fma-llm-results.json) and
[H3 LLM results](hardware-licm-llm-results.json).

## MOSS application regression

The application, original objects, shaders, numerical/allocator policy,
LoRA, prompt and settings are unchanged: MOSS-Image 1024x1024, four Euler steps,
CFG 1, seed 20261020, sigmas `[1,.910,.717,.024,0]`, rank-144 adapter and F16
storage/F32 accumulation. Exact private request equality with the earlier
matched measurement was checked without publishing its prompt or hash.
Each arm uses one fresh process, one initial generation and five warm repeats.
Only the shared driver shader object changes; persistent caches remain disabled.

| Arm | Initial including model load, s | Warm median, s | Change from fresh control | Change from existing 44.839066 s |
| --- | --- | --- | --- | --- |
| Common control | 110.397303 | 44.855207 | +0.00000% | +0.03600% |
| H1 | 110.342056 | 44.862632 | +0.01655% | +0.05256% |
| H3 | 110.349042 | 44.839622 | -0.03475% | +0.00124% |

Neither compiler candidate reaches the proposed 3% MOSS time reduction. No practical whole-image acceleration is qualified.

These are exploratory whole-image timings from one launch per arm.
Do not pool five same-process images as five independent launch pairs or infer
a causal speedup from the old single observation. Initial times include model
loading; they are not empty-OS-cache or isolated pipeline-compilation timings.
WAI/SDXL's 117.600 s/20-step record is a different workload and was not used.

All 18 newly generated PNGs have identical lossless scanlines; both candidate
sets also match the retained historical image. Full generation records retain
four finite DiT outputs, finite VAE output, 672 Q4/F32 and zero Q4/F16/invalid
accumulations, all 504 LoRA tensors and zero skipped tensors, zero nonfinite
values/fault retention, and the same 10 GiB owned pool. Warm current-use growth
is zero. These are owned-pool counters, not independent physical-VRAM occupancy
or a lifetime leak proof. Complete per-generation counters and warm samples
are in [H1 MOSS results](hardware-fma-moss-results.json) and
[H3 MOSS results](hardware-licm-moss-results.json).

After all comparisons, the exact original SELF was restored and fully read
back. Its original 14 gates, Turbo/upload cases, 16 fusion readbacks and 20 mask-15
kernel readbacks passed. Native and gateway owners match; both services are
ready with zero queued/running jobs and no fault retention. The service is
freshly restarted with weights unloaded and health `gpu_verified=false` in its
initial lazy-load state; first generation will reload them. No candidate is
active. See the [restoration receipt](hardware-restoration-results.json).


## Combined driver and applicability to other LLMs

The combined branch runs H1 followed by H3, preserving both guards and the
same arithmetic/visibility contracts. Both actual NIR host checks pass against
the combined source. The [integration ledger](hardware-integration-ledger.md)
distinguishes inherited correctness fixes from earlier disabled speed options;
this is not a union of every historical experiment. Its native test uses 256 dispatches per timing batch,
five new independent alternating AB/BA launch pairs, two warmups and five warm
batches per shape. No samples are pooled with the individual 16-dispatch series.
All batch medians exceed 1 ms, including 128x128. At 256x256/local size 64:

| Input | Wave | Control batch ms | Combined batch ms | Paired change | 95% interval |
| --- | --- | --- | --- | --- | --- |
| f16_input_f32acc | 32 | 25.97388 | 20.96356 | -19.284% | [-19.927%, -18.636%] |
| f16_input_f32acc | 64 | 21.39644 | 16.40132 | -23.081% | [-23.594%, -22.565%] |
| synthetic_nibble_f32acc | 32 | 26.79280 | 22.81104 | -14.885% | [-16.447%, -13.293%] |
| synthetic_nibble_f32acc | 64 | 22.95688 | 18.19384 | -20.772% | [-21.125%, -20.418%] |

The combined series passes 68,894,800 matrix scalar
readbacks and 10,485,760 additional mixed-half
diagnostic outputs. Each launch also passes the existing copy/fence/concurrent
fixture and ends through normal OS close. Actual captured code retains mixed
F32 FMA and the late invariant-addressing path; no new dot/matrix capability
or F16 accumulation is enabled. This establishes the tested kernel patterns,
not a universal LLM gain. [Full paired results](hardware-combined-results.json)
retain the remaining shapes, resource statistics and uncertainty method.

The unchanged small LLM is rerun against a fresh native control. All
7,392,000 GPU A/B scalars match; its CPU-reference NRMSE
remains 1.159915% against
the unchanged 1% limit. One launch per arm remains exploratory; these rates
do not describe a production-size LLM. [Combined LLM results](hardware-combined-llm-results.json).

The first combined LLM run stops at its final CPU-reference vector-file write,
after seven finite, repeat-identical GPU rounds. A subsequent launch cannot
write its initial log and receives no GPU permit. A read-only filesystem query
finds zero available blocks on the small scratch mount. All five closed LLM
output files are archived and verified byte-for-byte on the host before exact
removal reclaims 166,308,864 bytes; no model/settings/original artifact is removed.
The first failed vector file contains only 31,140,864 of the required 33,792,000
bytes. It is retained as incomplete evidence and excluded from throughput and
quality acceptance. Both titles use normal OS close. After this diagnosed
storage correction, a fresh bounded candidate launch completes all eight
rounds. The candidate runner adds only pre-inference filesystem metadata and
write/flush/fsync diagnostics; the compiler, backend libraries and arithmetic
are unchanged. The complete rerun is used in the table and full comparison.
This is a recorded test-infrastructure failure, not a relaxed numerical gate.
The native metadata query returns permission denied, which is recorded as
unknown capacity; the zero-availability observation comes from the separate
read-only helper. The initial runner did not capture the write errno.
[Storage-recovery evidence](hardware-combined-storage-results.json) retains
these limits and the excluded failure without exposing raw logs or paths.

| Arm | Prefill tokens/s | Decode tokens/s |
| --- | --- | --- |
| Fresh control | 13074.352 | 1529.574 |
| Combined | 12712.838 | 1512.949 |

MOSS is also rerun with a fresh process/control under the identical request,
application objects, F16-storage/F32-accumulation policy, allocator and caches.
Each arm has one initial generation plus five warm generations. Keep this
new control separate from the individual-arm control above.

| Arm | Initial including model load, s | Warm median, s | Change from fresh control | Change from existing 44.839066 s |
| --- | --- | --- | --- | --- |
| Fresh control | 110.407360 | 44.850576 | +0.00000% | +0.02567% |
| Combined | 110.407776 | 44.846181 | -0.00980% | +0.01587% |

All 12 new control/combined images match losslessly; finite/F32/LoRA admission
and generation checks pass, with stable warm owned-pool use and zero current-use
growth. See the [combined MOSS record](hardware-combined-moss-results.json).
Whole-inference benefit and acceptance must be read from the measured client
result, not calculated by adding the individual kernel percentages. The exact
original SELF is restored after this combined series as well; the restoration
record above covers the final state.

These compiler options are retained for future clients. A different LLM or
backend may contain more of the affected conversion/addressing patterns.
Unchanged MOSS time does not prove that a transform is unused and does not
justify rejecting it for every LLM. Establish applicability through each real
client's ISA, operator timing, prefill/decode and quality; global production
rollout remains separate from retaining useful opt-in code.


## Acceptance, rollback, and remaining scope

Keep the original service unchanged and preserve the H1/H3 comparison branches.
Their useful standalone transforms are integrated as selectable main source;
MOSS whole-generation improvement is not a source-merge condition. The
minimal target-kernel improvement is demonstrated; the broad application
quality/latency acceptance is not. The earlier completion experiment's two
30-minute soaks do not qualify these new compilers. Do not relabel the failed reference gate as passed or use a soak to claim
model quality. Standalone driver source integration is assessed separately. Full CTS, larger
matrix/Attention/Q4 formats, WAI/SDXL under its matched conditions, other MOSS
seeds/settings, all float modes, long KV contexts, thermal/lifetime
stability, other console revisions/firmware, other combinations/orders, and practical
inference speedup remain unproved.

The options remain available for future LLM qualification. A model/backend with
different dimensions, quantization, specialization and generated instructions
may exercise the improved patterns even when the measured MOSS fixture does
not show a whole-image gain. The absence of that gain does not establish that
the passes are unused, nor does one small LLM qualify or reject all LLMs.
Retaining an opt-in candidate is separate from a global production rollout.

The next useful shared-driver work is to capture real-client final ISA and
affected operator time with identical numerical policy, then restrict a useful
transform to measured patterns. Model-aware tiling, decoded-weight retention,
KV policy, and graph fusion belong in separate backend/application branches.
H4/H5 require critical-path/cold-start evidence before runtime changes.

The original application is the rollback artifact. Restore its exact SELF and
unchanged configuration, run its startup numerical admission, verify native
and gateway owner/ready/idle state, and disclose fresh model lazy-load state.
Uncertain completion retains resources for ordinary OS closure. Baselines,
failed measurements, licensing and upstream attribution remain intact. No
proprietary SDK/runtime binary, private prompt/image, credential or endpoint
is distributed. CI and GitHub Actions remain prohibited.
