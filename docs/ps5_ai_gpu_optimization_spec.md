# PS5 generative-AI GPU acceleration and driver optimization specification

Research date: 2026-10-21 JST. Targets: existing WAI image generation, separate MOSS Image project, and future LLM inference.

## 1. Conclusions and scope

**Retain Vulkan + PS5 RADV + ACO and first improve real-shape matrix products, Attention, and memory placement.** Fixed-hardware specialization is reasonable, but PS5 is not a PC NAVI21: specialize for its instruction differences, shared memory, and numeric requirements. Driver-update-only savings are unmeasured and cannot be promised.

Saved records identify WAI 117.600 seconds as **1 warm image** with V16/1024×1024/20 steps/LoRA + OpenPose. It is not a repeated mean for the latest build. Existing MOSS GPU measurements support prioritizing matrix products/Attention, but its different model/4 steps cannot be extrapolated to WAI 20 steps.

This work only reads source/saved records, compares public material, and writes specifications/evidence summaries. No arithmetic implementation changes to driver/shaders/apps, PS5 connections/startup/shutdown/deployment/log collection/generation/benchmarks. Do not infer MOSS completion from records to unlock hardware work; await owner confirmation. No CI including GitHub Actions. Actions was disabled before the new private repository's first push.

## # Evidence categories

| Label | Meaning |
| --- | --- |
| Public specification | Public Sony/AMD/Khronos/OSS-author information; not success in this app |
| Code inspection | Source implements it; distinct from build/deployment/all-input success |
| Existing measurement | Previously saved user-environment records read now; 0 new hardware measurements |
| Unverified | Insufficient evidence/measurements; no definitive supported/unsupported claim |
| Proposal/conditional estimate | Future experiment criteria/conditional calculation, not achieved performance or guarantee |

Extracted measurements, conditions, and original-file SHA 256 values are in the [evidence summary](evidence/ps5-ai-gpu-research-20261021.json). Original private prompts, images, credentials, endpoints, and private hardware-derived binaries are excluded.

## 2. Current GPU runtime

## # 2.1 Architecture

```mermaid
flowchart TD
  H[Windows: build, API relay, PNG retrieval] --> A[PS5 native app / stable-diffusion.cpp]
  A --> C[PS5 CPU: CLIP / Qwen, control, weight management]
  A --> G[GGML Vulkan: graphs, tensors, pipelines]
  G --> R[Statically linked PS5 RADV / Vulkan runtime]
  S[SPIR-V built from GLSL] --> R
  R --> N[NIR optimization → ACO → PS5-compatible GPU instructions]
  N --> W[PS5 winsys: Direct memory, submit, fences, cache]
  W --> O[Existing AGC / kernel services through public OSS declarations]
  O --> Q[Current port serializes submissions on the graphics ring]
  Q --> GPU[PS5 custom AMD GPU]
  C <--> M[CPU/GPU shared GDDR 6 / Direct pool]
  GPU <--> M
  A --> V[VideoOut: display, flip, dedicated display allocation]
  P[Future LLM app / llama.cpp etc.] -. Version and GPU results require separate verification .-> G
```

These records do not describe Windows learned inference. WAI uses CPU CLIP and Vulkan UNet/ControlNet/TAESDXL. MOSS uses CPU Qwen and Vulkan DiT/Attention/VAE. Generic LLM GPU-chat demonstration is separate.

The OS is a specialized FreeBSD-derived environment, not Linux amdgpu/KFD. Exact current kernel internals are unverified. Existing VideoOut services handle display; RADV compute handles inference. Display-format fixes are not AI arithmetic speedups. PC AMD Adrenalin replacement is not adopted.

## # 2.2 Versions and build provenance

| Component | Verified version/structure | Limitation |
| --- | --- | --- |
| PS5_Vulkan | Import `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed` | Probe/driver build foundation, not the WAI app |
| PS5_Mesa / RADV | Mesa **26.2.0**, pin `1ba9874f478657ccf6da72ce55f0260164cc0bd0` | Not upstream main or a PC distribution |
| ACO / NIR | Within the Mesa commit above; no independent ACO product version | Identify changes by Mesa pin/build configuration |
| Native SDK fork | Build records `b83202be73e930050e00de0f1b4d9ec46c0391bf`, based on public v0.42 | Distinguish initial PayloadSDK lock `b5efad5…` and other-purpose v0.44 |
| Host tools | LLVM/Clang 23.1.3, SPIR-V Translator 23.1.2, SPIRV-Tools 2026.4.1 | Host dependencies; target RADV LLVM shader backend OFF, ACO used |
| stable-diffusion.cpp | Initial lock `8cd731e7b4667eb8f40a153315b9a7125d09a58d` + local generated source/overlay | WAI V16/V18 and MOSS have different changes; initial lock alone cannot reproduce final SELF |
| Public Vulkan support | Fork advertises Vulkan1.4; formal conformance version 0.0.0.0 | Author CTS reports do not mean Khronos certification/all-function success |
| LLM | Lock references PS5LM; local comparisons reference another fork/llama.cpp | Exact deployed LLM commit/SELF/model/tokens per second are not established here |

Inspected workspace `dependencies.lock.json`, `docs/radv-build.md`, `cmake/ps5-engine/vulkan_icd_bridge.cpp`, `native/native_wai_controlnet_v16/ggml/ggml-vulkan.cpp`, and MOSS overlay. See [pinned Mesa](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0) and [PS5_Vulkan foundation](https://github.com/mihawk-99/PS5_Vulkan/tree/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed).

Native statically links `libvulkan_radeon.ps5.a` through an ICD bridge, rather than replacing desktop shared libvulkan/ICD JSON. Driver updates require matching relinked apps and artifact SHA 256 records.

## # 2.3 Hardware and available features

Standard PS5 public specs: custom RDNA 2-family GPU, up to 2.23GHz, about 10.3TFLOPS, 16GB GDDR 6,448GB/s. These nominal values do not grant the app all 16GB or 448GB/s. Do not apply the same table to PS5 Pro. [Sony specifications](https://blog.playstation.com/2020/03/18/unveiling-new-details-of-playstation-5-hardware-technical-specs/)

| Feature | Classification | Evidence and operational requirements |
| --- | --- | --- |
| FP32 compute | Implemented; prior measurements | WAI baseline arithmetic; MOSS Q4/LoRA retains F32 accumulation |
| FP16 storage/shaderFloat16 | Implemented; prior measurements | Startup capabilities/MOSS use; record storage/input/accumulation precision separately |
| Universal FP16 accumulation | Not adopted; failed prior tests | Old MOSS Q4 gate: 41/153 mismatches, max abs 0.0947755. FP16 capability alone does not establish numeric success |
| Packed FP16 arithmetic | Compiler implementation; per-shape speed unverified | Half precision does not automatically give 2× speed; inspect final ISA, conversions, F32-accumulation costs |
| INT8/integer-dot API | Implemented | Distinguish `shaderInt8`/integer-dot API presence from acceleration properties |
| Accelerated packed INT8 dot | Not exposed in current PS5 profile | winsys `has_accelerated_dot_product=false`; preserve known instruction workarounds, not fabricated capabilities. Not all low-level instructions remeasured |
| Q4_K quantization | Implemented; MOSS measured | Packed-weight decoding/multiply-accumulate, not INT4 tensor units |
| Native BF16 shader | Not exposed by current RADV | Mesa extension conditions require GFX11+, excluding current PS5 compatibility profile. BF16 storage conversion is separate |
| Cooperative matrix / WMMA / CDNA MFMA | Unsupported in current profile | RADV exposure requires GFX11+. RDNA 3/CDNA matrix instructions cannot be assumed on PS5 RDNA 2-family hardware; private custom instructions unverified |
| Subgroups/shuffle/reduce/Wave32/64 | Implemented; selection needs testing | Verify capability queries/final ISA. Backend may disable subgroupSizeControl; specifying an API size is insufficient |
| LDS/VGPR/scratch | Implemented | Check per-tile occupancy/spills. winsys disables flat scratch in favor of buffers; preserve existing workarounds |
| GPU timestamps | Existing MOSS measurements | Queue validBits 64, period 10ns; recheck other SELFs/firmware/queues |
| GPU performance counters | Unavailable in current port | `has_perf_counters=false`; utilization%, actual GDDR bandwidth/clocks unmeasured |
| Multiple queues/timeline | API implemented | Timeline uses runtime handling over binary sync; queue count is not concurrent execution capability |
| True asynchronous Compute | Unimplemented in current port | Compute/transfer serialize on graphics ring; safe public control of another PS5 compute queue unverified |
| CPU/GPU shared memory | Implemented; prior measurements | UMA `has_dedicated_vram=false`/all_vram_visible; CPU mappings/GPU VA still require management |
| Shader/Pipeline Cache | Mesa implementation | App persistent VkPipelineCache policy/hit rate unverified; separate from model/conditioning cache |

Current-profile unsupported means software exposure conditions were inspected, not all BF16/accelerated-INT8 silicon specifications independently established. See [PS5 winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c) for instruction differences and [physical-device code](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c) for extension conditions.

## # 2.4 Compilation, caches, memory, synchronization

SPIR-V passes through NIR to ACO instruction selection/register allocation/scheduling. The PS5 port combines a GFX10.3/NAVI21 compiler compatibility model with actual GC10.1.3-family differences. Device names do not authorize all PC instructions. [RADV architecture](https://docs.mesa3d.org/drivers/radv.html), [PS5 Mesa](https://github.com/mihawk-99/PS5_Mesa)

Distinguish at least:① built SPIR-V,② process-local pipelines,③ Mesa shader disk cache,④ app-persisted VkPipelineCache,⑤ model/conditioning/graph reuse. Mesa disk/pipeline caches exist, but WAI 117.6-second records lack③/④ hit/miss counts. Inspect existing file workarounds before reimplementing them. Future persistent keys include Mesa/ACO pin, shader hash, specialization, device/driver UUID, pipelineCacheUUID, numeric mode; do not mix ABIs. [Khronos pipeline cache](https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html)

Direct pools hold weights/workspace/CPU loans. WAI uses 512MiB regions; shaders/descriptors have 32bit VA-window limits. Largest contiguous space, placement, and lifetime matter beyond total capacity. Shared physical memory does not permit arbitrary CPU-pointer reuse as GPU pointers. Do not free before GPU completion or rewrite caches during async execution.

winsys already performs pre-submit cache handling and marker/fence observation; native includes CLFLUSHOPT + MFENCE. Coherence observations do not remove Vulkan execution/memory dependencies or ownership. CPU wait time includes GPU computation; do not propose removing all fence waits/barriers.

## 3. Saved performance and baselines

## # 3.1 Fixed conditions for WAI 117.600 seconds

| Item | Verified value |
| --- | --- |
| Configuration | WAI V16, WAI-Illustrious-SDXL v17.0,1024×1024 |
| Generation | 20 steps, CFG 5, Euler ancestral `euler_a`, seed 20261018 |
| Extensions | Manga LoRA strength 1, monochrome disabled; OpenPose ControlNet strength 1 |
| Inputs | Identical prompt/negative and size-matched control image; private fixture retained separately |
| Execution | PS5 CPU CLIP, Vulkan UNet/ControlNet/TAESDXL, FP32 arithmetic |
| Memory | Direct reservation 9,879,683,072B＝9422MiB, inference budget 8.75GiB |
| Cache | Same-process 256→1024 followed by identical 1024; model_loaded_before=true, CLIP 0.00 seconds |
| Time | Native `generation_seconds=117.599516`, rounded display 117.600 seconds, n=1 |
| Observed breakdown | UNet graph calls 76.813 seconds; ControlNet 32.135 seconds/20 calls; CPU wall including waits |
| Checks | Nonfinite 0, no CFG fallback, CPU CLIP outstanding borrowing 0, byte-identical saved 1024 baseline PNG |

PNG SHA 256:`98eaa144fa64e8160352709df84f34420249d09023f03e108682d95de9dd8b0d`. Original conditions were checked in workspace `docs/optimization-20261019.md` and its evidence JSON. Full model/LoRA/control hashes, historical shader-cache state, clocks, and temperature are not complete in this summary; new experiment manifests must supply them.

| Saved 1024 condition | Seconds | Comparison meaning |
| --- | ---: | --- |
| V10 app-cold | 184.026332 | Model unloaded, n=1, OS disk cache not flushed |
| V16 app-cold | 161.397149 | Same user generation settings, n=1; whole configuration including allocation/CFG fallback changes |
| V16 first 1024 after 256, conditioning miss | 132.951936 | Model loaded, CLIP 15 seconds; not fully warm |
| V16 next identical 1024, conditioning hit | 117.599516 | Historical warm reference used here |

The approximately 12.3% decrease 184.026→161.397 is a single observation including app changes. The difference from 117.6 cannot be assigned to drivers alone. Later WAI V18 and different conditions exist, including another catalog at 124.176–124.446 seconds and IP/masks. Keep these separate. Future **V16 reference and current-version baseline series** require distinct IDs.

UNet 76.813/ControlNet 32.135 seconds are not exclusive GPU durations; adding them does not establish residual CPU overhead.117.6 seconds alone cannot determine utilization/effective TFLOPS. Warm CLIP is 0 seconds, so GPU offload is not a primary saving for this case.

## # 3.2 MOSS: priorities verified in a separate workload

Saved `moss-dit-gpu-profile-20261021.md/.json` measured 19.831548 seconds across 2 complete DiT GPU forwards at 1024. This profiles **earlier DiT optimization mask 15, before additional kernels**, not exclusive whole-generation/all 4-forward timing.

| GPU parent-operation category | Seconds | Share of sampled intervals |
| --- | ---: | ---: |
| FFN up/gate＋down | 7.962438 | 40.15% |
| Flash Attention | 5.039632 | 25.41% |
| QKV | 2.975969 | 15.01% |
| Attention output O | 0.995355 | 5.02% |
| LoRA down/up and associated work | 1.263481 | 6.37% |
| RMS alone | 0.324258 | 1.64% |

Matrix shaders'66.56% is another classification of the same timestamps; do not add it. Attention was about 5% at 256, so 1024 priorities cannot use small images alone.

A prior same-core optimization mask 0→15 comparison measured 51.146425→47.760891 seconds, 6.62%. These are **MOSS-specific**4 Euler steps/CFG 1/seed 20261020/Q4_K main/rank 144 F32 adapter/dedicated sigmas. Implemented changes include within-generation text projection/2 refine-layer/RoPE reuse, SiTU, norm/modulation/residual, Q/K RoPE, LoRA ADD/packing.

Latest documents at inspection time, `moss-dit-kernels-20261021.md/.json`, report existing results adding **separate kernel mask 15 + target Attention occupancy adjustment** to optimization 15. Implemented: per-GEMM Q4→F16 temporary decoding/F32 accumulation for FFN/QKV/O, LoRA vec 4,512-lane RMS fusion, limited shared-KV Attention.

| Added-kernel comparison | First 1024 after 256 | Next 1024, same process | Mean of 2 observations |
| --- | ---: | ---: | ---: |
| Contemporaneously remeasured old version | 47.800313 s | 47.162467 s | 47.481390 s |
| Added kernel 15 + FA occupancy adjustment | 45.415880 s | 44.839066 s | 45.127473 s |

Mean difference 4.96% combines first/next 1024 with differing cache states in 2 sequential observations, not alternating controlled warm statistics. Compare corresponding 1024 positions too. Original-LDS-limit shared-KV averaged 51.578863 seconds and was rejected; removing the limit only for that path was adopted. **This changes shader resources, not the driver.**

Old/new PNGs differ: 1024 MAE 3.5000/255, PSNR 28.91dB. Existing gates plus 20 GPU tests passed, but equal quality/arbitrary prompts/long-term stability remain unverified. Owned Direct high-water/final usage increased 96MiB; physical reservation stayed fixed. Do not recount these existing results as new implementation/proposal effects. Further Q4 GEMM epilogue fusion remains. The preceding table does not profile latest kernel 15; reprofile first.

That profiler's DiT submit-driver total 0.033984 seconds covers DiT only, about 0.0711% of full 47.777175-second generation. Even hypothetical reduction to 0 via direct AGC saves at most about 34ms within this scope. Fence wait 40.313510 seconds includes GPU work; AGC cannot justify eliminating 40 seconds without changing GPU execution.

Earlier FFN chunk 2048 was about 8.03% slower; F16 LoRA saved about 637.875MiB while adding about 1.55% time. Wave32/WG 256 VGPR reduction did not improve speed; earlier BK 64/Wave64 was about 1.78% slower. **Fewer registers, half precision, or larger tiles are not automatically faster.** Recent limited-kernel success does not generalize to other shapes/occupancy settings.

## # 3.3 Bottleneck assessment

| Target | Verified | Unverified/next measurements |
| --- | --- | --- |
| WAI | Large UNet/ControlNet calls; first run also CLIP/weight preparation | Operator GPU times, actual bandwidth, arithmetic efficiency, pipeline compile counts |
| Fragmentation | Old WAI: 160MiB request, total free 762.53MiB, largest span 152MiB failure | Latest size/LoRA-switch contiguous-space behavior |
| MOSS | Earlier sampled GEMM/Attention dominance; later limited-kernel savings | Kernel 15 reprofiling, all forwards, repeated distribution, independent contributions/quality |
| Synchronization/CPU | Excessive log fsync partly fixed already | Separate CPU recording/GPU idle/dependency waits; do not repropose completed fixes |
| GPU utilization/bandwidth | GPU timestamps previously obtained | Busy rate, DRAM counters, effective TFLOPS unmeasured; timestamps do not establish utilization |
| LLM | Vulkan/public PS5LM references exist | Selected binary, offload, prefill/decode, KV size, tokens/s unestablished |

## 4. Driver/runtime comparison

| Approach | State/prerequisites | Reuse/cost | Performance outlook/decision |
| --- | --- | --- | --- |
| Vulkan + RADV + ACO | Existing generation; PS5 winsys/instruction differences implemented | Retains GGML graphs/shaders/gates; shape-specific kernels are local changes | First choice: measure ISA/bandwidth/dispatch; driver-update-only multiplier unknown |
| Direct AGC Compute | RADV already uses AGC submission; some native components public | New backend must handle shader metadata/registers/descriptors/VA/barriers/fences/cache/errors | Identical ISA does not automatically accelerate GPU math; useful only if CPU submission dominates |
| ROCm/HIP | PS5 outside official support; no verified PS5 HSA/HIP runtime | Port runtime, queues, signals, code-object loader, memory, exceptions, OS backend | Large research effort; difficult to justify for a few kernels; multiplier unknown |
| HIPIFY source conversion | Public CUDA C++→HIP C++ tools | Adapt CUDA APIs, warps, libraries; HIP conversion does not solve PS5 runtime | Algorithm/tile reference or limited port |
| ZLUDA-like binary compatibility | Public CUDA-compatibility projects exist | Broad API/ABI, PTX, libraries, memory/sync/OS maintenance | No PS5-operation evidence; full custom compatibility for a few AI operations is discouraged |

## # 4.1 Vulkan/RADV/ACO optimization requirements

For each shader compare SPIR-V, final ISA, VGPR/SGPR, LDS, scratch, loads/stores, conversions. Prioritize F16 storage/F32 accumulation, Q4 decode fusion, vector loads, constant specialization. New pins alone are not evidence of speedup. Never enable unsupported dot/WMMA instructions.

Choose few Wave32/64, workgroup, tile, split-K candidates per model shape. Fixed head 128/tokens 4202 permit branch removal/unrolling through specialization, but measure spills, LDS, occupancy loss. Preserve cross-subgroup reductions, tails, noncontiguous tensors. [AMD RDNA guide](https://gpuopen.com/learn/rdna-performance-guide/), [occupancy](https://gpuopen.com/learn/occupancy-explained/), [Khronos specialization](https://docs.vulkan.org/samples/latest/samples/performance/specialization_constants/README.html)

Cache improvements target cold compilation/restart reuse, not already-compiled warm cases. More API queues alone do not provide async Compute. First reduce unnecessary single-ring submits/copies. Defer separate hardware queues until public safe ownership/dependency/recovery contracts are established.

UMA work should retain GPU-visible weights, preallocate workspace, check aliasing with actual buffer ranges, and reuse after GPU completion. Adopt zero-copy only from measurements including CPU cache handling/GPU contention. Do not remove all barriers or simply alias CPU pointers.

## # 4.2 Scope of direct Sony AGC use

A limited backend invoking existing PS5 RADV native services through public OSS declarations and legitimate execution privileges is a **research design candidate**. Non-Vulkan dispatch needs compute binaries, PS5 metadata, bindings, commands, synchronization/cache handling. Do not assume access to or redistribute Sony's private SDK.

[opengnm-psbc](https://github.com/PS4-OpenGNM/opengnm-psbc) provides public SPIR-V→NIR→ACO compilation. Its concrete README hardware verification covers PS4 VS/PS, not full PS5 compute. Do not assume PS4 GNM containers/CsShader directly work with PS5 AGC; PS5 metadata/ISA compatibility needs separate gates.

Initially coexist through **exclusive sequential backend switching**, with no concurrent writes. Do not privately reuse VkBuffers/fences without public external-memory/semaphore contracts. First compare a GEMM on independent buffers, fixing shader/ACO code, dtype, layout, inputs, GPU timing. Distinguish CPU-recording differences from changed GPU instructions/placement. Moving whole GGML graphs is difficult; decide feasibility before expanding beyond limited kernels.

### 4.3 AMD ROCm / HIP

At research time, AMD public documentation listed ROCm Core SDK10.1.0; HIP and other components use separate versions. Linux/Windows support does not imply a PS5 driver release. [AMD releases](https://rocm.docs.amd.com/en/latest/about/release-notes.html), [compatibility](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html)

Standard native Linux uses amdgpu and `/dev/kfd`/`/dev/dri`. Windows/WSL use other backends; creating Linux device nodes on PS5 is insufficient. [AMD runtime prerequisites](https://rocm.docs.amd.com/en/latest/install/docker-containers.html)

Required ports include① HSA/ROCr or alternative backend,② HIP APIs/streams/events/launch,③ target code objects/loader/kernel ABI,④ queues/doorbells/signals or AGC translation,⑤ memory/atomics/coherence,⑥ fault handling,⑦ BLAS dependencies. Unmodified RDNA/CDNA/wave/MFMA-dependent rocBLAS, Composable Kernel, Triton binaries are not established as usable.

First evaluate licensed single-operation formulas/tiling/load designs manually ported to GLSL/SPIR-V. Full ROCm can imply person-months or more, an uncertain effort impression rather than a commitment. Limited Vulkan kernels permit operation-level interruption/comparison while preserving image generation.

## # 4.4 CUDA compatibility/conversion assessment

[HIPIFY](https://github.com/ROCm/HIPIFY) converts source; it is not a PS5 CUDA-binary runtime. [ZLUDA](https://github.com/vosen/ZLUDA) is a public non-NVIDIA compatibility example, not PS5 performance evidence. cuBLAS/cuDNN/NCCL coverage, PTX versions, dynamic codegen, atomics, stream semantics, and PS5 OS integration are separate problems.

Reconsider compatibility only with enough CUDA assets to justify sustained shared-runtime maintenance. For workloads concentrated in GEMM, Attention, and quantized decoding, porting designs into a few Vulkan kernels is more reasonable. Compatibility itself does not accelerate GPU instructions.

## 5. Optimization layers by AI operation

| Use/operation | Primary layer | Proposal | Driver/instruction role |
| --- | --- | --- | --- |
| WAI UNet/Transformer GEMM/conv | GPU kernel/app | Gather actual M/N/K/strides; tiles, im 2col reuse, vector loads, fixed-dimension dispatch | Inspect ACO spills/F16 conversion/loads; preserve PS5 capabilities |
| MOSS FFN Q4 up/down | GPU kernel | Compare tile-load reuse, LDS, F32 accumulation, exact epilogues against per-GEMM predecode | No accelerated-INT8 assumption or full Q4 dense expansion |
| Attention | GPU kernel/graph | Compare head 128 tiles, layout/copy, split-K with current limited shared-KV; preserve softmax | Subgroups/LDS/occupancy; do not recount adopted LDS-limit removal |
| FP16 mixed precision | Shader/numeric policy | F16 storage/input, F32 accumulation/softmax; per-operation precision | Inspect packed ISA; no BF16/WMMA substitution |
| LoRA | App/kernel | Preserve independent q/k/v, rank/scale, existing ADD/pack fusion; examine GEMM epilogues | Withdraw if registers/reads grow; adapter changes in cache keys |
| ControlNet | Graph/kernel | Retain CFG batching, share shape-specific workspace, measure/reduce weight retransfers | Driver alone cannot infer graph/conditions |
| Weight/activation reuse | App/GGML allocator | Separate immutable/scratch, size classes, preallocation, largest-span monitoring, post-completion recycling | Preserve VA/alignment/cache/fence contracts |
| CPU CLIP/Qwen | App/backend | Stage cold/cache-miss offload; evaluate memory tradeoffs | Warm WAI CLIP 0 seconds differs from LLM decode; retain CPU if capacity fails |
| LLM Q4/other quantized GEMM | GGML Vulkan kernel | Separate large-M prefill GEMM/small-M decode matvec; decode-MAC fusion, coalesced reads | Respect dot-acceleration queries; no tensor-core assumptions |
| LLM KV cache | App/Attention kernel | Fix type/layout/context/GQA/append locality; separate quality tests for quantized KV | Evaluate barriers/aliasing, long-context bandwidth/capacity |
| Prefill/decode control | App/graph | Batch/ubatch, command reuse, minimize per-token CPU sync/readback | Preserve required completion; never read unfinished logits/KV |
| Future multi-PS5 | Scheduler/network | Start with independent requests/model per console; token-level splitting separate | Do not treat multiple GDDR pools as one VkDevice |

Measure independent-request throughput before single-LLM tensor parallelism. Splitting depends on per-layer transfers, actual bandwidth, roundtrip latency, and synchronization. Reject when `Tcomm >= bytes/Bnet + messages*latency` exceeds saved computation. No assumed high-speed inter-PS5 GPU interconnect.

## 6. Priorities and adoption criteria

Expected effects below are not measured multipliers. Conditional estimates use section 7 and require updates after testing. High/medium/low are relative to current code.

| Priority/candidate | Target | Feasibility/difficulty | Expected effect/evidence | Risks | Verification | Adopt/withdraw |
| --- | --- | --- | --- | --- | --- | --- |
| P0 provenance/timestamps/shapes | App/measurement | High/low–medium | Reprofile latest kernel 15; measurement is not acceleration | Query overhead/overlap | B0/B3/B4, instrumentation OFF control | Target 100% valid, 0 extra submit/wait, at most 1% end-to-end overhead; otherwise coarsen |
| P1 further FFN/Q4 specialization | Kernel/ACO inspection | High/high | Earlier FFN 40.15%; hypothetical 20% target reduction gives 8.03% within that sample; latest share unknown | Precision, VGPR/LDS, tails | B1 real shapes+B5, existing predecode control | Target 5% kernel-median/3% overall, retain gates; withdraw on noise/quality failure |
| P1 Attention tiles | Kernel | Medium–high/high | Earlier 25.41%; hypothetical 20% gives 5.08% within sample; latest share unknown | Softmax, LDS, long sequences | B1/B5/B6 by head/length, current adjusted control | Same targets; restrict/withdraw if only 256 improves or p95 worsens above 5% |
| P1 workspace/fragmentation | App/GGML | High/medium | Address measured contiguous-space failures; speed unestimated | Lifetime, alias, reservation | B7, size/adapter switches | Largest span covers request+margin, 0 leaks; restore placement on OOM |
| P2 exact epilogue/copy fusion | Kernel/graph | Medium/medium–high | Reduce dispatch/read-write; do not recount prior 6.62% | Order, LoRA branches, registers | B1/B3/B5, independent q/k/v | Gates+identical PNG for exact paths; sub 3% speed may be separately accepted for memory |
| P2 F16 storage/F32 accumulation | Kernel/app | Medium/medium | Bandwidth/capacity savings; exclude universal FP16 arithmetic after MOSS failure | Conversion, accuracy, cold cache | B1/B5/B8 | No relaxed thresholds; withdraw as speed measure absent evidence exceeding prior F16-LoRA slowdown |
| P2 persistent pipeline cache | App/driver cache | Medium/medium | Only saves cold compilation; warm effect unknown | Stale/corrupt cache, I/O | B0/B3, compile times/hits | Target 5% cold-median gain, no warm regression; defer if compilation negligible |
| P2 separate LLM prefill/decode | GGML/app | Medium/high | Optimize large GEMM/bandwidth matvec separately; local baseline unmeasured | Offload gaps, KV accuracy | B6/B8, same GGUF/context | Target 5% pp/tg independently; restrict if other p95 worsens above 5%; reject quality loss |
| P3 staged CPU-encoder offload | App | Medium/high | Cold/prompt-miss CPU time only; warm CLIP 0 seconds cannot improve | GPU capacity/model switching | B5 cold/miss+B7 | Full-time and capacity gains together; not warm-only justification |
| P3 ACO/NIR pin/local fixes | Compiler/driver | Medium/high | Concrete ISA spill issue required; pin-only effect unknown | Instructions, ABI, regressions | B1–B8, same shader | Target 5% operation/3% overall, preserve PS5 workarounds; restore archive on faults/numeric failure |
| P3 submission/waits | Driver/runtime | Medium/high | Only measured idle gaps; MOSS DiT submit scope about 34ms | Spin, timeouts, release races | B3/B4, CPU/idle gaps | Actual critical-path gain; no barrier removal justified by wait wall |
| P4 limited AGC kernel | GPU control/compiler | Unknown/high | Candidate only if CPU dispatch dominates; same-ISA gain unproven | Metadata, sync, ownership | Section 8 identical kernel | Target 5% overall plus justified cost; retain RADV if GPU equal/CPU gain tiny |
| P4 true async Compute | Driver/OS | Unknown/high | Overlap only with independent work/spare resources | Hangs, cache, recovery | B4/B8 after public queue proof | Explain dependencies/ownership first; reject if slower than one ring |
| Deferred full ROCm/HIP port | Runtime/driver/compiler | Low/very high | Potential asset reuse, no PS5 speed evidence | Missing KFD/HSA/ABI, cost | Separate single-kernel/minimal-runtime study | Establish APIs/cost cap first; stop if limited Vulkan suffices |
| Deferred full CUDA compatibility | Runtime/compiler/libraries | Low/very high | Asset portability, not direct acceleration | API, licenses, maintenance | API inventory/representative kernels | Reject absent quantified large asset reuse |

Numbers are **proposed adoption targets**, not predicted achievements. Differences below uncertainty count as no difference. Adoption for another goal such as OOM relief must separately record that goal and speed cost.

## 7. Estimating improvement

## # 7.1 Theoretical versus effective performance

Nominal FP32 ceiling is about 10.3TFLOPS, reduced by dynamic clocks, shared memory, instruction mix, occupancy, and dependencies. F16 storage alone does not give 2× the ceiling or imply INT8 TOPS. GEMM useful work is `F=2*M*N*K` (FMA=2 FLOP); record Q4 unpack/scaling/softmax separately.

Use `Peffective = F / GPU_seconds` and `Blogical = logical_read_write_bytes / GPU_seconds`. Do not infer TFLOPS from whole-image time without known FLOPs. Without actual DRAM bytes, call it logical bandwidth; cache-driven apparent values above 448GB/s are not DRAM bandwidth.

Roofline reference: `P <= min(Pcompute, Bmeasured * arithmetic_intensity)`. Missing Bmeasured/full work currently makes WAI theoretical efficiency/utilization **incalculable**. Gather inputs via B1/B2/B4.

## # 7.2 Conditional estimates

Only with measured exclusive critical-path fraction f and target speedup s use `Tnew = T0*((1-f)+f/s) + added_overhead`. **Hypothetically**, accelerating 25% by 2× of 117.6 seconds with 0 overhead gives 102.9 seconds (12.5% reduction). f=25% was not measured for WAI and is no roadmap promise.

For sampled MOSS intervals, hypothetical 20% FFN reduction gives `19.831548 - 7.962438*0.20 = 18.2390604 seconds`;20% Attention reduction gives 18.8236216 seconds. These are **sensitivity estimates for 2 sampled forwards only**, not percentages applicable to full 47.76-second generation or WAI 117.6 seconds. Interactions prevent adding savings.

Use actual reservations/budgets rather than nominal 16GB. WAI 9422MiB/budget 8.75GiB differs from MOSS10GiB/budget 9.5GiB/outside reserve 1GiB; do not apply the latter to WAI without authorization. Dense F16 decoding alone needs at least 2W bytes for W weights, plus original Q4, activations, adapters, workspace. Even 9.5GiB solely for weights caps at about 5.1 billion elements, less in practice. Compare limited caches against current per-GEMM scratch, not unchecked whole-model predecode.

Rough LLM decode bound: `Ttoken >= bytes_actually_read_per_token / Bmeasured`. Reading all weights per token can make weights/KV bandwidth dominant, but GQA, cache, batching, actual reads matter. Do not promise tokens/s using nominal 448GB/s.

## 8. Benchmark specification

**All execution here is future planning; none is performed in this task.** No automatic CI/console polling/retries. After owner-confirmed MOSS completion, evaluate limited scope using existing safe shutdown/recovery procedures.

## # 8.1 B0: reproduction manifest and cache conditions

Record hardware, firmware, SELF/archive SHA 256, source commit/diff hash, SDK/toolchain, Mesa/ACO, shader/SPIR-V hashes, driver/device/cache UUIDs, queue/capabilities, reservation/budget, precision, model/tokenizer/LoRA/VAE/control hashes, input fixture hash, sampler/sigmas/seed, steps/CFG, batch/ubatch/context, backend/fallback. Private input text is excluded; record fixture IDs/hashes.

Separate cache axes: C1 app/model unloaded, C2 same-process loaded model/conditioning miss, C3 same-settings conditioning hit, C4 process restart/persistent shader-pipeline hit, C5 dedicated experimental miss. Without OS-cache flush, label OS cache uncontrolled, not fully cold. Preserve existing caches through separate experimental namespaces.

After warmup, target at least 3 alternating A/B pairs, 5 valid warm samples/arm, and 3 app-cold samples/arm. Save median, range, p95, mean, standard deviation, raw data, exclusions; small-n p95 is not stable population estimation. Preserve existing MOSS maximum 4 attempts/process, using normal restarts. If temperature/clocks unavailable, record alternation, rest intervals, run order, and uncertainty.

## # 8.2 Measurement groups

| ID/target | Inputs/conditions | Outputs/comparison |
| --- | --- | --- |
| B1 FP32/F16/INT8/Q4 products | Squares 256/512/1024/2048, actual M/N/K, LLM M=1/32/512; verify K3072/8192, head 64/128 against models; tails, strides, transpose | GPU ns, 2MNK/time, dtype/accumulation, ISA, VGPR/LDS/spills; report nonaccelerated INT8 honestly; unexposed BF16/cooperative=N/A |
| B2 bandwidth/transfers | Fill/read/copy/triad, 1MiB/16MiB/256MiB/512MiB, cache-exceeding working sets within pool; separate CPU→GPU, GPU→CPU, flush | Copy 2B/t, defined triad 3B/t; logical bandwidth, CPU memcpy, mapping/cache costs; UMA is not PCIe |
| B3 dispatch/compile/sync | Empty/minimal kernels, repeats 1/10/100/1000, single-command batching/multiple submissions, separate compile/cache miss/hit | CPU recording/submit/wait, GPU intervals, ns/dispatch, compile counts; no direct extrapolation from empty to large kernels |
| B4 CPU/GPU correlation | IDs across graph→command→submit→GPU→fence→readback; separate loading/allocation/compile/host math | Label exclusive/inclusive scopes; separate GPU sums/spans/idle gaps; wait wall is not CPU overhead |
| B5 full images | WAI V16 section 3.1, current WAI separate ID; MOSS4steps/sigmas/rank 144 separate fixture | Native/API times separate, cold/warm, steps, phases, fallback, PNG/finite; 256 smoke, 1024 primary |
| B6 LLM prefill/decode | After fixed commit/GGUF/tokenizer: prompt 128/512/2048, decode 128, context 512/2048/8192 if capacity permits; fixed batch/ubatch, KV, GQA, offload | Separate prefill/decode tokens per second, TTFT, token p50/p95; state inclusion of prompts/tokenization/loading/sampling/network |
| B7 capacity/fragmentation | 256→1024→256, LoRA/control switches, context growth, limited OOM boundaries within budget | Reserved/owned/live/peak, CPU borrowing, largest span, allocation/failures, post-GPU retained usage; no RSS/GPU-peak summation |
| B8 numerics/quality/stability | Kernel fixture→all gates→fixed image/LLM corpus→continuous tests | Gates below, 0 faults/NaN/Inf/timeouts, resource return, retrieved-output equality; errors are not fast runs |

Separate LLM pp/tg according to [official llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md). Comparisons need actual arguments/pinned commits; PS5 feasibility requires preliminary host checks and later hardware gates.

## # 8.3 Timestamp validity and uncertainty

1. Each startup queries queue timestampValidBits, device timestampPeriod, and query support. Do not hardcode historical 64bit/10ns; 10ns is a unit, not accuracy assurance.
2. Measure ordered intervals on the same queue. Start boundaries exclude preceding work; ending stages/barriers ensure target compute completion. Compute-stage timestamps alone do not prove adjacent-dispatch nonoverlap; fix the Vulkan timestamp rules used.
3. Check availability/read back after existing completed fences. No extra query WAIT/submit/queue-idle in hot paths. Respect query reset/reuse lifetimes and record host cache operations.
4. Handle wraps using validBits; exclude 0bit/unavailable/misordered/overflow results with reasons. Never directly subtract across queues/CPU clocks. Without working calibrated timestamps, do not align absolute CPU/GPU time.
5. Compare empty queries, known short/long repeated kernels, and measurement ON/OFF. Check GPU span versus CPU-completion bounds; report overhead. Noise-level differences are not improvements.
6. Parent-graph/shader classifications summarize the same dispatches. Retain scope/parent IDs; do not sum inclusive scopes. Timestamps cannot measure CU busy%, DRAM counters, or clocks.

Basis:[Khronos Queries](https://docs.vulkan.org/spec/latest/chapters/queries.html). Additional local accuracy verification remains undone.

## # 8.4 Numeric, quality, long-term acceptance gates

Precision-preserving fusion/placement requires original-GPU tensor comparisons, all existing gates, and byte-identical fixed-fixture PNGs by default. Changed operation order records max abs/relative, RMSE, nonfinites without relaxed tolerances. Latest MOSS Q4 tolerance abs 0.001+rel 0.01; fusion/Attention abs 2e-5+rel 2e-5. CPU high-precision small-matrix references supplement, not replace, PS5 proof. Prior kernel 15 pixel differences remain limited evidence in 3.2, not automatic future-quality acceptance.

Manage mixed precision/quantized KV as separate quality changes. Proposed minimums: fixed-image SSIM>=0.99/LPIPS<=0.01, no visible semantic/composition/ControlNet degradation; LLM corpus relative perplexity regression<=1%, plus logits error/top-k agreement. These are **uncalibrated provisional thresholds**; stricter existing gates take precedence. Metrics alone do not guarantee semantic quality; changed quality acceptance must be explicit.

Start with limited fixtures, then repeats separated by normal shutdown, and later authorized continuous tests. Final target: 100 same-condition requests or at least 2 hours, 0 faults/timeouts/nonfinites, 0 monotonic retained-owned growth or worsening largest spans. Do not lift current MOSS caps to run this now. On failure, no retries/forced kill/manual release of ambiguous GPU resources; use existing stop/normal recovery.

## # 8.5 Fair RADV/AGC comparison

Fix compiler pin, shader hash, precision, buffer placement, work, clocks/cache. First compare a GEMM:① CPU recording/submit,② GPU time,③ sync/readback,④ error. Different machine code means compiler/kernel differences too, not API alone. AGC must provide identical cache/fence guarantees; do not compare by removing them.

If GPU time for identical instructions stays equal and only CPU differs, evaluate that contribution on the full critical path. If public information cannot establish metadata/synchronization, leave comparison unperformed and stop.

## 9. Recommended architecture

Retain common GGML graphs/tensors and RADV default backend; future **PS5 kernel registry selected by capabilities + shape + dtype + adapter**. Unknown shapes/precisions fall back. PS5 name alone is insufficient; match actual properties/extensions/build manifests.

Each candidate defaults OFF, with independent numeric gates, time/capacity evidence, supported shapes, archive/SELF hashes, and fallback reasons. Fuse one operation group per experiment; quantization/step changes are separate. Preserve APIs, formats, ControlNet/LoRA, CPU-fallback conditions. Removing features is not an equal-quality speed comparison.

Drivers own capabilities/VA/submission/sync/cache; compilers generate instructions; kernels own formulas/reuse; apps own graphs/lifetimes/model conditions. **Operation-aware work such as GEMM/Attention reuse, LoRA fusion, and KV layout belongs in kernels/graphs more naturally than drivers.**

AGC remains a limited-backend candidate only after quantified need. Do not integrate ROCm/HIP/CUDA compatibility into the current default path.

## 10. Roadmap, success criteria, rollback

This is future planning, not current implementation permission or MOSS completion. CI/GitHub Actions remain prohibited throughout; manual host checks only unless the owner changes instructions.

| Stage | Work/prerequisites | Success | Stop/rollback |
| --- | --- | --- | --- |
| 0 Current | Read-only research, specification, private downstream/evidence, no console | Sources/categories, 117.6 conditions, unknowns, criteria; Actions disabled/runs 0 | Revert docs only; driver/SELF unchanged |
| 1 Future host preparation | After resumption instruction: manifests, profiles, shapes, limited prototypes | Compile/static/host references pass; default OFF; retain prior artifacts | Withdraw on compile/ABI failures; host success is not console success |
| 2 Reestablish baseline | **Owner confirms MOSS Image completion**, then limited normal-procedure hardware tests | B0–B8, distinct current WAI/V16/LLM series, valid timestamps | Stop faults/memory anomalies; normally restore SELF/config/archive |
| 3 Kernels first | Compare GEMM→Attention→exact fusion→allocator separately | Section 6 targets, gates, capacity, p95, quality | Disable per-shape switches; restore on errors/noise/OOM |
| 4 Limited compiler/driver | Concrete ISA, compile/submit/idle issue verified | Same-shader gain/nonregression; preserve PS5 workarounds | Restore pin/SDK/archive/SELF/cache namespace together |
| 5 AGC comparison | Public metadata/sync/ownership contracts established | Correct kernel/full contribution, target 5%, justified maintenance | End migration on tiny gain/unknown contracts; retain RADV |
| 6 LLM/multiple consoles | Single-device pp/tg/KV quality fixed | Quantify shape-specific pp/tg, long context, independent throughput | Prefer independent requests if sharding communication exceeds benefit |
| Deferred research | Full ROCm/HIP, full CUDA compatibility, separate compute queue | Separate API/OS matrix, cost cap, limited-feasibility decision | Do not start/continue if existing Vulkan meets the goal |

Rollback is more than git revert: retain matching verified SELF, RADV archive, configuration, shaders, numeric mode, cache namespace. Confirm job completion/idle/OS shutdown, then recover without firmware/system-area changes or model damage. No switching is performed in this task.

## 11. Sources and open questions

## # Local material reviewed

| ID | Source-project-relative documents | Purpose |
| --- | --- | --- |
| W1 | WAI `docs/optimization-20261019.md` / `optimization-20261019-evidence.json` | 117.599516 seconds, 13 successes, conditions, PNGs |
| W2 | WAI `docs/unet-profile-logsync-20261019.md` | CPU-wall limits, completed fsync fixes, fragmentation |
| W3 | WAI `docs/radv-build.md` / `dependencies.lock.json` | Mesa/SDK/host-toolchain provenance |
| W4 | WAI `docs/feature-classification-20261019.md` | V18 distinct conditions/scope |
| M1 | MOSS `docs/moss-dit-gpu-profile-20261021.md/.json` | GPU/query profiling, CPU submits |
| M2 | MOSS `docs/moss-dit-fusion-20261020.md` | Existing fusions, 6.62%, numeric/memory limits |
| M3 | MOSS `docs/moss-turbo-memory-options-20261020.md` | Chunk/F16-storage decisions/tradeoffs |
| M4 | MOSS `docs/moss-dit-kernels-20261021.md/.json` / `docs/status.md` | Latest inspected kernel baseline, 2-observation mean, image differences,+96MiB |
| M5 | MOSS `docs/moss-mixed-precision-20261020.md` / `moss-performance-optimization-20261020.md` | FP16 rejection/F32-accumulation correction |
| W5 | WAI `docs/moss-performance-mixed-20261020.txt` / `moss-operator-optimization-20261020.txt` | Historical precision/tile comparisons; no extrapolation to Turbo4 |
| W6 | WAI `docs/PS5LM-comparison-20261018.txt` | Public-LLM/image-generation condition differences |
| C1 | Mesa winsys/physical device, WAI V16 backend, MOSS overlay | Distinguish API advertisement, implementation, unmeasured candidates |

These are inspection-time snapshots and may change elsewhere. [Evidence JSON](evidence/ps5-ai-gpu-research-20261021.json) fixes key document hashes/extracts. It assumes no redistribution of raw logs; owners retain private fixtures locally.

## # Additional public primary sources

[llama.cpp Vulkan build](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) is a general backend reference, not PS5 assurance. [AMD ROCm Windows driver release](https://www.amd.com/en/resources/support-articles/release-notes/RN-RAD-ROCM-10-01.html) is PC distribution, not a PS5 specification. Preserve licenses/NOTICE when importing OSS; exclude private AGC SDKs, unusable-rights shader/compiler code, and hardware-extracted modules from dependencies/artifacts.

Required open items:① exact current SELF/full-source correspondence,② full WAI GPU operator profile,③ availability of actual bandwidth/clocks/busy%,④ deployed LLM/pp/tg/KV baseline,⑤ public AGC metadata/interoperability contracts,⑥ long-term/arbitrary-input stability. Keep each unverified until established.

## Update after the owner's development-resumption instruction

The owner explicitly confirmed PS5-side completion and authorized development
and hardware verification, limited to Vulkan driver acceleration shared by
MOSS/LLM. Statements above excluding implementation/hardware work record the
research phase; current experiments follow the resumption instruction in
`AGENTS.md`. CI/GitHub Actions remain prohibited.

A minimal Vulkan program without models or GGML was created first.
The [profiling branch](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-profile)
verified 3 cases, 111 integer readbacks, and completed fences on unchanged RADV.
The [synchronization branch](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-submit-wait)
changes only marker-cache handling for already-completed queues and compares
the same minimal program.

Completed-fence hot-loop queries measured about 350→32 ns per call (median of
31 blocks). Full dispatch showed no clear initial difference; additional
comparisons differed by only about 1–4%. Independent launches per arm remain
insufficient; inference acceleration and long-term stability are unverified.
The candidate remains default OFF on its experimental branch. The original
MOSS SELF/service were restored and verified. WAI's 117.600 seconds and MOSS
generation times are not extrapolated into driver-improvement percentages.
Detailed conditions, summaries, hashes, acceptance criteria, and reproduction
steps are recorded on the synchronization branch in
`docs/experiments/submit-wait/idle-marker-20261021.md`.
