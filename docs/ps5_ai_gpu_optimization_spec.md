# PS5 AI GPU and shared-driver optimization specification

This specification belongs to PS5 Vulkan Inference, an unofficial downstream
derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
The upstream driver/probe foundation and PS5_Mesa port retain their attribution
and licenses; see [UPSTREAM.md](../UPSTREAM.md). The research snapshot is dated
2026-10-21. Later bounded driver measurements are reported separately in
[the qualification record](experiments/submit-wait-qualification.md).

## 1. Objective, scope, and evidence

Improve shared Vulkan/RADV execution for PS5 image generation and LLM inference.
Keep existing models and functionality intact. Fixed hardware permits targeted
code generation and execution policies, provided capability queries, numerical
requirements, and native platform workarounds remain correct.

The current implementation experiment changes queue completion only. Kernel,
compiler, memory, AGC, HIP, and compatibility proposals below are not implied
to be implemented by their inclusion. Application-specific FFN tuning remains
outside the current common-driver phase. No CI may run.

| Evidence label | Meaning |
| --- | --- |
| Public specification | A published platform/API fact; not successful execution by this fork |
| Source inspected | A code path or capability condition exists at a named revision |
| Historical measurement | A retained result from an earlier application or upstream run |
| Downstream measurement | The exact bounded console/artifact comparison in the qualification report |
| Proposed estimate | A conditional calculation with stated assumptions; not achieved speed |
| Unverified | Missing implementation, runtime proof, input coverage, or reliable measurement |

The [research evidence summary](evidence/ps5-ai-gpu-research-20261021.json)
retains selected original conditions and source hashes. Private input text,
images, tokens, endpoints, weights, and raw console captures are excluded.

## 2. Current execution architecture

```mermaid
flowchart TD
  W[Windows build and API relay] --> A[PS5 native image or LLM application]
  A --> CPU[PS5 CPU: text encoding, graph control, sampling]
  A --> G[GGML Vulkan tensors and pipelines]
  S[GLSL to SPIR-V] --> N[Mesa NIR and ACO]
  G --> R[Statically linked PS5 RADV]
  N --> R
  R --> P[PS5 winsys: Direct allocation, cache, submit, completion]
  P --> K[Existing native AGC and kernel services]
  K --> Q[Current graphics-ring submission]
  Q --> GPU[PS5 custom AMD GPU]
  CPU <--> M[Shared GDDR6 and application-owned Direct pools]
  GPU <--> M
  A --> V[VideoOut display path]
```

Windows is a build/transport host in these measurements, not the inference
device. Historical WAI uses PS5 CPU CLIP and Vulkan UNet/ControlNet/TAESDXL;
MOSS uses CPU text encoding and Vulkan DiT/Attention/VAE. The small native
llama.cpp fixture is a separate inference application and quality gate.

The native environment is FreeBSD-derived. Linux amdgpu/DRM/KFD and PC Adrenalin
packages are not drop-in PS5 drivers. Exact kernel internals are unverified.
VideoOut presentation and GPU compute are distinct performance concerns.

### Pinned software

| Component | Qualification/research input | Boundary |
| --- | --- | --- |
| PS5_Vulkan import | `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed` | Upstream foundation and historical results |
| PS5_Mesa / RADV / NIR / ACO | `1ba9874f478657ccf6da72ce55f0260164cc0bd0`, Mesa 26.2.0 | ACO is identified by the Mesa revision, not an independent product version |
| Native SDK fork | `b83202be73e930050e00de0f1b4d9ec46c0391bf`, public v0.42 basis | Other SDK locks are not interchangeable |
| Small LLM fixture | llama.cpp `04f7226a2c12c7f382c545a6db5a034266aa53cb` | stories15M Q4_0; not a production-model qualification |
| Image applications | Separate WAI/MOSS repositories and local overlays | A generic dependency lock does not reproduce each final SELF |

RADV is linked as a static archive into the native title. A driver update needs
the corresponding relinked SELF, source manifest, and artifact digest; replacing
a desktop ICD JSON is not the delivery method. Keep native allocator/platform
members when replacing a common winsys object.

### Available features and unknowns

| Feature | Classification | Required interpretation |
| --- | --- | --- |
| FP32 compute | Implemented and exercised | Minimal exact kernels and application paths have bounded evidence |
| FP16 storage / shaderFloat16 | Implemented and exercised | Record storage, multiplication, and accumulation types separately |
| Universal FP16 accumulation | Not adopted | Historical MOSS Q4 gate failed 41/153 checks, max absolute error 0.0947755 |
| Packed FP16 instructions | Compiler support; per-shape benefit unverified | Inspect final ISA, conversions, occupancy, and spills |
| INT8 types / integer-dot APIs | Source support | API availability does not imply accelerated dot instructions |
| Accelerated INT8 dot | Not exposed by the pinned PS5 profile | `has_accelerated_dot_product=false`; portable INT8 tests do not prove acceleration |
| Q4 model operations | Exercised in applications | Unpack/scaling/multiply-accumulate, not an INT4 tensor-unit claim |
| Native BF16 / cooperative matrix | Not exposed by the current profile | Preserve Mesa feature conditions; no silicon-wide absence claim |
| CDNA MFMA / RDNA3 WMMA | Not a supported design assumption | Do not compile another architecture's matrix instructions for PS5 |
| Subgroups and Wave32/64 choices | Source/API support; selection needs proof | Query features and inspect the generated stage; a requested size is insufficient |
| LDS / VGPR / scratch | Available with platform workarounds | Preserve flat-scratch restrictions; measure resource pressure per kernel |
| GPU timestamps | Exercised | Tested queue reports 64 valid bits and 10 ns period; external calibration unproved |
| GPU busy/clock/DRAM counters | Unavailable in this port's measurement path | Do not manufacture utilization or actual-bandwidth percentages |
| Multiple logical queues | Exercised | Current submission is serialized on the graphics ring |
| Independent asynchronous Compute | Not implemented/qualified here | Separate native queue ownership and safe overlap remain research |
| UMA / GPU-visible Direct memory | Exercised | Shared physical memory still needs valid mappings, addresses, cache, and lifetime |
| Shader/Pipeline Cache | Mesa source support | Application persistence and hit rate require their own evidence |

Standard PS5 public nominal figures are about 10.3 TFLOPS FP32, 16 GB GDDR6,
and 448 GB/s. They are not available application capacity, measured clocks,
or measured bandwidth, and should not be applied to PS5 Pro. See the
[original Sony hardware specification](https://blog.playstation.com/2020/03/18/unveiling-new-details-of-playstation-5-hardware-technical-specs/).
The driver-reported NAVI21 name is a compatibility profile, not a PC-board identity.

### Compilation, caches, and memory ownership

SPIR-V passes through NIR optimization and ACO instruction selection, register
allocation, and scheduling. Preserve PS5 instruction/ABI differences. Inspect
the final ISA before crediting packed math or fewer spills with a speedup.

Separate built SPIR-V, in-process pipelines, Mesa disk cache, application
VkPipelineCache, and model/conditioning/graph caches. Cache keys need source and
shader identity, specialization, precision, device/driver UUIDs, cache UUID,
and ABI. Preserve real caches through separate experimental namespaces.

Direct reservations, live use, high-water marks, free bytes, and largest free
extent are different. Shader-code/table address windows are not the same as
ordinary descriptor-addressable device memory. Do not equate CPU pointers with
GPU addresses or add CPU RSS to overlapping Direct mappings.

## 3. Baselines and observed bottlenecks

### Historical WAI reference

The 117.600-second figure is a rounded single warm observation:
`generation_seconds=117.599516`. Conditions are WAI V16, WAI-Illustrious-SDXL
v17.0, 1024x1024, 20 steps, CFG 5, Euler ancestral, seed 20261018, manga LoRA
strength 1, and OpenPose ControlNet strength 1. CLIP runs on the PS5 CPU;
UNet/ControlNet/TAESDXL use Vulkan FP32. The model was already loaded and the
matching conditioning was cached; CLIP time was 0.00 s.

Direct reservation was 9,879,683,072 bytes (9422 MiB), with an 8.75 GiB inference
budget. Reported UNet graph wall time was 76.813 s and ControlNet wall time
32.135 s over 20 evaluations. These include waits and are not additive exclusive
GPU intervals. Neither GPU utilization nor effective TFLOPS can be derived
from total image time alone.

Other retained WAI observations are V10 app-cold 184.026332 s, V16 app-cold
161.397149 s, and V16 loaded/conditioning-miss 132.951936 s. They include different
application/cache conditions and must not be pooled as driver-only improvements.

### Historical MOSS kernel work

A pre-additional-kernel sample of two complete 1024 DiT forwards spans
19.831548 s of GPU time: FFN 7.962438 s (40.15%), Attention 5.039632 s (25.41%),
QKV 2.975969 s, output projection 0.995355 s, LoRA/related work 1.263481 s, and
standalone RMS 0.324258 s. Alternative shader classifications overlap these
intervals and must not be added. The latest operator fractions need reprofiling.

Historical application fusion reduced a single comparison from 51.146425 to
47.760891 s. Later kernel/occupancy observations were 45.415880 and 44.839066 s,
versus contemporaneous older-kernel 47.800313 and 47.162467 s. These are
application shader changes and sequential observations, not this fork's driver
gain or a controlled warm average. A two-observation mean is not an alternating
A/B study. An earlier shared-KV variant slowed down and was rejected.

Earlier/later kernel images differed (reported MAE 3.5000/255, PSNR 28.91 dB),
so prior kernel work does not establish equal-quality outputs for all prompts.
Historical F16 LoRA storage saved about 637.875 MiB with about 1.55% time cost;
larger FFN chunks, lower register counts, or larger tiles were not automatic wins.

Measured DiT driver-submit calls in one profile totaled 0.033984 s, about 0.0711%
of that 47.777175-second generation. Eliminating that measured scope entirely
could save only about 34 ms under an unchanged-GPU-time assumption. Its
40.313510-second fence-wait wall includes GPU work and cannot be deleted as CPU cost.

### Downstream common-driver comparison

With application objects/shaders unchanged, MOSS's fixed-control median is
44.851573 s and candidate median 44.839260 s (-0.027453%). The existing matched
repeat is 44.839066 s; the candidate differs by +0.000433%. All 12 new images
and the historical matched image agree. This establishes no practical full-image
speedup. The small LLM has exact GPU A/B vectors but fails its CPU-reference
NRMSE limit. These facts supersede any earlier unqualified idle-marker estimate.

## 4. Execution-platform comparison

| Route | Useful scope | Missing work / cost | Decision |
| --- | --- | --- | --- |
| Vulkan + PS5 RADV + ACO | Existing application path; shared resource/queue fixes and targeted codegen | Requires native archive/SELF reproducibility and regressions | Recommended common execution foundation |
| Direct AGC Compute | A limited identical-kernel comparison through publicly documented OSS interfaces | PS5 shader metadata, bindings, ownership, dependencies, recovery; high maintenance | Research only until public contracts and actual critical-path benefit are proved |
| ROCm / HIP | Reuse licensed algorithm/source ideas and inventory required APIs | HSA/ROCr or replacement, HIP streams/events/launch, code objects, queues/signals, memory/atomics, libraries | No native PS5 runtime established; a high-cost port, not a driver download |
| HIPIFY / CUDA compatibility | Source translation or compatibility research for valuable CUDA assets | OS/runtime API coverage, PTX/library versions, atomics, dynamic codegen, licenses | Not native CUDA execution; justify asset reuse before a separate feasibility project |

ROCm Linux backends depend on kernel/runtime facilities such as amdgpu/KFD.
Creating device nodes does not implement them on PS5. Windows/WSL releases
also do not establish console support. [AMD's compatibility matrix](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html)
is a product-support reference, not a PS5 port.

[opengnm-psbc](https://github.com/PS4-OpenGNM/opengnm-psbc) is a public compiler
reference. PS4 shader-container evidence is not proof of PS5 AGC Compute
metadata compatibility. Do not depend on a nonpublic Sony SDK or unavailable-rights code.

Start any direct-AGC experiment with separate buffers and sequential exclusive
backend switching. Do not share private VkBuffer/fence internals without a
public interop contract. Keep compiler, ISA, precision, placement, and work
identical so API overhead is separated from code-generation effects.

[HIPIFY](https://github.com/ROCm/HIPIFY) translates source; it does not supply a
PS5 CUDA-binary runtime. Compatibility layers such as [ZLUDA](https://github.com/vosen/ZLUDA)
are research references, not console support or performance evidence. Porting
a few Vulkan kernels can be more economical than maintaining broad CUDA,
cuBLAS/cuDNN/NCCL, HSA, and OS compatibility.

## 5. Optimization layers by operation

| Operation | Primary layer | Candidate | Driver/compiler responsibility |
| --- | --- | --- | --- |
| UNet/Transformer GEMM or convolution | Kernel/application | Actual M/N/K tiling, vector loads, reusable transforms | Correct ISA, spills, descriptors, and capability exposure |
| MOSS FFN Q4 | GPU kernel | Decode/load reuse and F32-accumulating tiles against current predecode | Do not assume accelerated INT8 or expand the entire model unchecked |
| Attention | Kernel/graph | Head/sequence-specific tiles, K/V reuse, layout and softmax | Subgroup/LDS/resource choices and valid dependencies |
| Mixed precision | Kernel/numerical policy | F16 storage or multiplication with F32 accumulation | Final ISA/conversion audit; no unsupported BF16/WMMA |
| LoRA / ControlNet | Application/kernel | Adapter/weight reuse and exact epilogues; retain independent Q/K/V | Preserve precision, addressing, and cache keys; do not infer graph semantics in winsys |
| Workspace and weights | Application/GGML allocator | Immutable/scratch separation, size classes, largest-span monitoring | VA/alignment/cache/fence/lifetime contracts |
| CPU text encoder offload | Application/backend | Cold or prompt-cache-miss partial offload | Capacity and backend coverage; warm CLIP=0 has no such saving |
| LLM prefill | GGML Vulkan/kernel | Large-M GEMM, batch/ubatch recording | Valid common submit/compile mechanisms |
| LLM decode | GGML Vulkan/kernel | Small-M matvec and coalesced quantized reads | Completion/logit visibility; no premature readback |
| KV cache | Application/Attention | Fixed-type append/layout/locality; separate quantized-KV experiment | Aliasing, barriers, capacity, and long-context correctness |
| Multiple PS5s | Scheduler/network | Independent request workers first | Separate devices/memory pools; measure communication before model sharding |

Shape-aware math, adapter fusion, and KV layout are generally better kernel or
application changes than driver changes. A common compiler/winsys modification
is justified by shared ISA, compilation, allocation, submission, or completion
evidence, with the application held constant.

## 6. Priorities, risks, and acceptance

These are proposed goals, not promised speedups. High/medium/low compare cost
within this codebase. All candidates retain original numerical thresholds.

| Candidate / layer | Feasibility / difficulty | Expected effect and basis | Risk | Verification and success | Withdrawal |
| --- | --- | --- | --- | --- | --- |
| Provenance/profile / measurement | High / medium | Finds real shape/critical-path work; no direct speed claim | Query overhead and overlapping scopes | B0/B3/B4; valid results, no added submit/wait, target <=1% overhead | Coarsen instrumentation if it perturbs work |
| FFN or Attention / kernels | Medium-high / high | Large historical sampled fractions; current shares unknown | Precision, LDS, spills, tails | B1/B5/B6; proposed >=5% target-kernel and >=3% whole-workload reduction | Quality failure, noise-only gain, p95 regression above 5% |
| Workspace / allocator | High / medium | Capacity/contiguous-space relief; no unmeasured speed estimate | Aliasing and in-flight reuse | B2/B7; required largest span plus margin, no retained growth | OOM, unsafe lifetime, or worse fragmentation |
| Exact fusion / kernel/graph | Medium / high | Fewer dispatches and reads/writes; do not recount existing fusion | Operation order and register pressure | B1/B3/B5/B8; exact-path image equality and measured critical-path gain | Changed quality or bandwidth/register slowdown |
| F16 storage/F32 accumulation | Medium / medium | Capacity or bandwidth; not universal 2x math | Conversion and accumulation changes | B1/B5/B8; declare capacity/speed goal and retain thresholds | F16 accumulation regression or no net goal benefit |
| Persistent cache / runtime | Medium / medium | Cold compilation/restart reuse only | Corruption, stale ABI, I/O | B0/B3; proposed >=5% cold gain, warm non-regression | Compilation negligible or invalid cache compatibility |
| LLM pp/tg/KV / backend | Medium / high | Separate compute-heavy prefill and bandwidth-sensitive decode | Offload gaps and context quality | B6/B8; same model/context, proposed >=5% selected-phase gain | Quality failure, other-phase p95 regression above 5% |
| Common ACO/NIR / compiler | Medium / high | A concrete instruction/spill issue, not a blind pin update | ABI/instruction/regression | Same SPIR-V, B1-B8; proposed >=5% operation and >=3% overall | New faults, unsupported ISA, numeric regressions |
| Submit/completion / driver | Medium / high | Only measured host overhead/idle gaps; current fast path saves queries but not MOSS | False completion, cache and lifetime races | B3/B4 plus native/application gates | Any unsafe dependency or failed acceptance; retain default off |
| Direct AGC / platform | Unverified / high | Potential only if full critical path is dispatch dominated | Metadata, ownership, recovery | Same-ISA bounded kernel; proposed >=5% overall and justified maintenance | Unknown public contract or negligible net gain |
| Async Compute / driver | Unverified / high | Overlap only with independent work and spare resources | Hangs, contention, cache | Prove public queues and actual overlap, then B4/B8 | API-count-only claim or slower than one ring |
| ROCm/HIP/CUDA / runtime | Low / very high | Asset reuse, not measured PS5 acceleration | Missing ABI/OS/library coverage | Separate API/license/cost inventory and minimal feasibility gate | Limited Vulkan work meets the need at lower cost |

## 7. Estimation rules

For GEMM, useful work is `2*M*N*K` FLOPs, counting an FMA as two operations.
Report unpack/scaling/softmax separately. Effective rate is known useful work
divided by measured GPU seconds. Logical bandwidth is defined bytes divided by
that interval; it is not a DRAM counter.

Only with an exclusive measured critical-path fraction `f` and target speedup `s`
use `Tnew = T0 * ((1-f) + f/s) + added_overhead`. As a hypothetical illustration,
accelerating 25% of 117.6 s by 2x with zero overhead gives 102.9 s. That WAI
fraction was not measured and is not a promised result.

Within the two-forward historical MOSS sample only, reducing FFN time by 20%
gives `19.831548 - 7.962438*0.20 = 18.2390604 s`; reducing Attention by 20% gives
18.8236216 s. Neither estimate applies directly to whole-image time or another
kernel revision, and the savings cannot simply be added.

Capacity uses actual reservations and free extents. A fully decoded F16 model
needs at least two bytes per weight plus original quantized weights, activations,
adapters, and workspace. Nominal 16 GB is not all available to a title. For
decode, weight/KV bytes per token and measured bandwidth bound time; nominal
448 GB/s does not establish tokens/s. Multi-console sharding also costs at
least transfer bytes/network bandwidth plus message latency and synchronization.

## 8. Benchmark specification

### Reproduction manifest and cache states

Pin console/firmware context, source and diff, SDK/tools, Mesa/ACO, archive/SELF,
shader/module digests, queue/capabilities/UUIDs, pool budgets, precision, and
model/tokenizer/LoRA/control fixtures. Record exact image settings and LLM
prompt/generated/context lengths, batch/ubatch, offloaded layers, and KV type.
Keep private text and credentials outside shareable records.

Separate process/model cold, loaded-model conditioning miss, conditioning hit,
restart with persistent shader/pipeline hit, and dedicated experimental miss.
Do not call the OS cache cold without an actual controlled flush. Maintain
warmups separately. Use alternating independent launch pairs where practical,
at least five valid warm samples per arm, and explicit cold sample counts.
Small-n p95 is not a stable population estimate. Preserve all tail observations.
Keep the deployed MOSS service contract; do not reintroduce an obsolete
four-attempt limit into the current unlimited service.

| Group | Work | Required outputs |
| --- | --- | --- |
| B0 provenance/caches | Exact inputs, process order, per-cache condition | Manifest, artifact identities, warmup/sample/launch counts |
| B1 matrix/numerics | FP32/F16/portable INT8/Q4; actual M/N/K, M=1 decode, tails/strides | GPU time, defined operations, reference error, ISA/resource evidence when available |
| B2 memory/transfers | Cache-sized and larger copy/read/write/triad; UMA host mapping and flush | Payload vs read+write bytes, CPU/GPU time, no PCIe assumptions |
| B3 dispatch/compiler/sync | Minimal kernels, batching, individual submits, cache hit/miss | Recording, submit, wait, compile, query and dispatch cost separately |
| B4 correlation | Graph/command/submit/GPU/fence/readback IDs | Inclusive/exclusive scope, spans and idle gaps; no wait-as-CPU-cost shortcut |
| B5 images | Exact WAI fixture or separate MOSS four-step fixture | Initial/warm native and API times, actual steps, output equality, phase/quality gates |
| B6 LLM | Fixed GGUF/tokenizer, separate prefill/decode, context growth within budget | pp/tg, TTFT, latency distribution, placement, full logits and quality |
| B7 capacity/fragmentation | Mixed sizes/holes, resolution/adapter/context changes | Reserved/live/peak/free/largest span, failures, post-completion retained use |
| B8 quality/stability | Kernel references, model corpus, bounded continuous runs | Finite outputs, thresholds, faults/timeouts, ownership, and resource return |

### Timestamp reliability

Query valid bits, period, and support at startup; historical 64-bit/10 ns values
are not universal constants. Use ordered intervals on the same queue, with
correct stages/dependencies and completed-fence readback. Respect query reset
and reuse. Reject unavailable, wrapped/misordered, or invalid results with reasons.
Do not subtract absolute CPU and GPU timestamps or unrelated queues without a
working calibration contract.

Compare short/long known work, empty-query cost, ON/OFF instrumentation, CPU
completion envelopes, and long-copy slopes. Internal consistency is not an
independent clock calibration. Timestamps alone do not supply clock, busy%,
CU utilization, or actual DRAM traffic. See [Khronos query semantics](https://docs.vulkan.org/spec/latest/chapters/queries.html).

### Quality, stability, and AGC comparison

Precision-preserving driver changes require full original-GPU output equality
on fixed fixtures, all existing gates, and finite results. Declare numerical
tolerances before measuring. The small LLM's existing limits are max absolute
logit error <=0.5, NRMSE <=1%, and cosine >=0.999; its NRMSE gate currently fails.
Do not reinterpret exact driver A/B equality as passing that reference test.

Longer future stability targets can include 100 requests or at least two hours,
with zero faults/timeouts/nonfinites and no monotonic retained-use growth. Those
targets are not covered by the completed 30-minute-per-arm microbench soaks.
On uncertain completion, retain resources and use normal title shutdown.

A direct-AGC comparison must hold compiler, code, layout, buffers, precision,
work, and dependencies constant. Measure recording/submit, GPU work, and
sync/readback separately. Stop if public metadata/ownership contracts cannot
be established; do not create a speedup by removing synchronization guarantees.

## 9. Recommended architecture

Retain Vulkan/RADV as the common backend. Match optimizations to actual
capabilities, shapes, dtype, and adapter state, with explicit fallback. Shared
winsys/compiler changes belong on common-driver branches; model-specific math
belongs on separate kernel/application branches. Preserve LoRA, ControlNet,
model formats, existing numeric modes, and fallback semantics.

Keep each candidate off by default until correctness, quality, latency,
capacity, and stability meet its predeclared criteria. Cache namespaces, SDK,
archive, SELF, and shaders are part of the rollback unit. AGC, ROCm/HIP, CUDA
compatibility, and real asynchronous queues remain separate feasibility tracks.

## 10. Roadmap and rollback

| Stage | Required result | Success / rollback |
| --- | --- | --- |
| Documentation and baseline | Provenance, attributed historical facts, exact fixtures, CI disabled | Revert documentation independently; never alter evidence |
| Manual host preparation | Focused compile/ABI/static/reference checks | Preserve pins/artifacts; withdraw incompatible prototypes |
| Minimal native driver test | Known owner, exact readbacks, timeouts/concurrency and bounded stress | Stop on faults or uncertain completion; normal OS closure |
| Application regression | Identical MOSS inputs/objects and fixed LLM contexts with full outputs | Keep failed gates; restore original application; no automatic adoption |
| Further common-driver/compiler experiment | A measured shared bottleneck and isolated factor | Require end-to-end contribution and non-regression; restore matched archive/SELF/cache |
| Optional kernel/AGC/runtime research | Separate authorization, public contracts, bounded feasibility | Prefer the lower-cost proven route; stop on unproved ABI or quality |
| Production qualification | Appropriate model corpus, long contexts, independent launches and stability | Current bounded tests do not satisfy this stage |

The completion snapshot fix and optional fast path are separate source branches.
The latter remains unadopted after the current failed LLM reference and unresolved
tail gates. GitHub Actions and all other CI remain prohibited throughout.

## 11. Sources and unresolved work

Primary references include the pinned [PS5_Vulkan import](https://github.com/mihawk-99/PS5_Vulkan/tree/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed),
[PS5_Mesa source](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0),
[RADV architecture](https://docs.mesa3d.org/drivers/radv.html),
[AMD RDNA guidance](https://gpuopen.com/learn/rdna-performance-guide/),
[Khronos pipeline-cache guidance](https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html),
and the [pinned llama.cpp source](https://github.com/ggml-org/llama.cpp/tree/04f7226a2c12c7f382c545a6db5a034266aa53cb).

The retained research JSON identifies WAI/MOSS source-document snapshots and
historical conditions. The qualification JSON identifies the newer bounded
driver series. Missing actual busy/clock/DRAM counters, current full operator
profiles, public AGC interop contracts, larger-model quality, full CTS for these
artifacts, and lifetime stability remain explicit unknowns. Public support
matrices and upstream test reports do not close these downstream gaps.
