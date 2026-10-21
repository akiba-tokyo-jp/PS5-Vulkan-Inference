# PS5 GPU hardware and instruction optimization research

Research date: 2026-10-21. This document belongs to the unofficial downstream
derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
Credit for the native driver, platform probes, Mesa port, and their historical
observations remains with upstream; see [UPSTREAM.md](../UPSTREAM.md).

This specification records the research stage before implementation. It does
not itself enable a driver, compiler, shader or configuration change. No PS5
program or benchmark was run for that research stage. Subsequent authorized
implementation and native measurements are recorded separately in the
[compiler qualification report](experiments/hardware-compiler-qualification.md).
The original research measurements and acceptance criteria remain intact;
CI and GitHub Actions remain prohibited.

The later [2026-10-22 architecture review](ps5_driver_architecture_review.md)
extends the source/hardware audit to 51 candidates, including build, queue,
synchronization and memory-manager replacement designs. Its CPU-only evidence
and current console-testing prohibition are separate from this earlier study
and its historical implementation results.

## 1. Conclusions and scope

The recommended execution foundation remains Vulkan, PS5 RADV, NIR, and ACO.
The best first instruction-level investigation is FP16 input with **FP32
accumulation**, especially conversion folding into `v_fma_mix_f32`, followed by
resource-aware scheduling, vector loads, and quantized-data reuse. These are
useful to multiple clients and do not require a new proprietary runtime.

There is no established PS5 matrix-engine shortcut in the inspected profile.
RDNA 2's published dot-product list is not evidence that each instruction works
on this console. Accelerated dots are disabled in this port, and upstream has
negative console evidence for `v_dot4_u32_u8`. FP16 packed FMA and FP16-input
FP32 FMA are different operations; only the former has two FP16 results per
instruction, with FP16 accumulation. AGC cannot add arithmetic units or make an
unsupported instruction valid.

The five prioritized implementation candidates are specified in section 9.
Their follow-on implementation/disposition is tracked in the linked compiler
report: H1 and H3's compiler arm are integrated selectable source with bounded
qualification; a global H2 override is
withdrawn, and H4/H5 runtime changes require measured need. Application-specific
FFN, Attention, ControlNet, LoRA and KV-cache algorithms remain separate
kernel/application work.

### Evidence categories

| Label | Meaning and limit |
| --- | --- |
| Public hardware/API specification | Vendor or standards documentation; not proof of this title's execution |
| Source inspected | Present at the pinned source; a reported limit can be a modeled value |
| Upstream console observation | A retained upstream experiment, attributed to its revision and scope |
| Downstream console measurement | Previously saved qualification evidence; no new measurement here |
| Not exposed / not implemented | A current software boundary; not necessarily a proof about every transistor |
| Unverified | Missing instruction, precision, firmware, resource, or performance evidence |
| Conditional estimate | A calculation from explicit assumptions; not an achieved improvement |

### Reproducible source boundary

| Input | Revision / role |
| --- | --- |
| Downstream documentation baseline | `8b66941590d69cc4e3a928d70884866501b50b8e` |
| PS5_Vulkan upstream | `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed` |
| PS5_Mesa, including RADV/NIR/ACO | `1ba9874f478657ccf6da72ce55f0260164cc0bd0`, Mesa 26.2.0 |
| Public native SDK fork | `b83202be73e930050e00de0f1b4d9ec46c0391bf` |
| Original bounded driver qualification | `b52300a7995c40eed5763409673c8c4a024a204f`; implementation remains on its experiment branch |
| opengnm-psbc comparison | `a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92` |
| Application evidence | Selected existing [research receipts](evidence/ps5-ai-gpu-research-20261021.json) and [qualification report](experiments/submit-wait-qualification.md) |

Local source inspection covered the pinned Mesa checkout and the existing
MOSS Vulkan overlay. The SDK checkout was at
`b5efad528e0ac1b8289f39d72a0e890ff68ff0a6`; the inspected AGC header has the
same Git blob as at the qualification SDK pin above. The MOSS overlay has
application changes beyond its dependency lock; it is not claimed reproducible
from that lock alone. No private raw
inputs, model weights, native binaries, or machine endpoints accompany this page.

## 2. Oberon, gfx1013, and desktop RDNA 2

Oberon is a useful PS5 SoC identifier, not an instruction-capability contract.
Sony describes the original PS5 as a custom RDNA 2-based GPU with 36 active CUs,
up to 2.23 GHz, about 10.3 TFLOPS, 16 GB GDDR6, and 448 GB/s nominal bandwidth.
These are whole-system/peak specifications, not application memory availability
or sustained inference throughput. This page concerns that baseline PS5 family;
PS5 Pro or a different firmware/hardware revision requires a separate profile.
[Sony's original hardware disclosure](https://blog.playstation.com/2020/03/18/unveiling-new-details-of-playstation-5-hardware-technical-specs/)

`gfx1013` is a compiler/IP model, not a synonym for a fully enabled desktop
gfx1030 board. LLVM groups gfx1013 with GFX10.1 targets, while the PS5 Mesa port
uses a GFX10.3/NAVI21 compatibility identity with selected GC 10.1.3 traits.
Neither naming convention alone settles PS5 instruction behavior.
[LLVM target reference](https://llvm.org/docs/AMDGPUUsage.html#processors),
[pinned PS5 identity construction](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c#L129)

| Topic | General AMD reference | PS5-specific evidence / consequence |
| --- | --- | --- |
| SIMD execution | RDNA uses SIMD32 execution and supports Wave32/64 | Both sizes are relevant; generated wave size must be recorded, not inferred from the NAVI21 name |
| Compute topology | A WGP combines two CUs | The port supplies CU/topology constants; its comments mark engine/CU layout inputs as provisional pending topology probes |
| Shader target | Desktop gfx1030 has a defined instruction/feature set | Compatibility target plus explicit exceptions; do not remove those exceptions |
| Accelerated dots | RDNA 2 ISA lists FP16, INT16, INT8, and INT4 dots | Current port disables the common acceleration flag; upstream integer-dot failure is narrower evidence than an exhaustive opcode survey |
| Scratch | Desktop targets can use flat scratch subject to their ABI | PS5 upstream records faults for that path; retain the working buffer-scratch lowering |
| Wave identification | Desktop GFX10.3 provides a compute wave-ID path | Port disables `has_cs_wave_id`; preserve its alternate subgroup-ID construction |
| Image/cache features | Desktop cards can have RB+, VRS, and large Infinity Cache | Do not inherit these from NAVI21. PS5 has non-RB+ layout workarounds; no large desktop Infinity Cache is established here |
| Queues / OS | PC RADV normally uses amdgpu/DRM facilities | Native Direct memory and AGC submission replace that interface; there is no drop-in PC driver package |

The detailed upstream audit explicitly leaves legacy `v_mad_f32` availability
and GFX10.1-specific shader hazards unresolved. Retargeting all ACO output from
GFX10.3 to gfx1013 could change instruction selection, register allocation,
hazard handling, and ABI assumptions simultaneously. It is not a safe default
optimization. First create host disassembly comparisons, then investigate one
supported instruction or workaround at a time.
[Upstream target audit](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--ray-queries-work-the-chip-description-audited-against-gfx1013)

## 3. Arithmetic, lane communication, and local memory

### Capability and performance matrix

| Facility | Pinned implementation / evidence | AI use and performance boundary |
| --- | --- | --- |
| FP32 FMA | Available; existing image/LLM and minimal GEMM paths exercised | General accumulation and reductions; nominal peak calculation below is not a measured GEMM rate |
| FP16 storage and scalar arithmetic | Source support and existing native application evidence | Reduces tensor traffic; promotion, arithmetic, and accumulation types must be listed separately |
| Packed FP16 `v_pk_fma_f16` / `v_pk_fmac_f16` | Packed-math flag enabled; NIR vec2-16 vectorization exists | Two half-precision FMA results, not two FP32 accumulations; per-kernel emission and gain unverified |
| `v_fma_mix_f32` | `has_fma_mix=true`; ACO has mixed-input/conversion optimization paths | One FMA with selectable half/full inputs and F32 result. Candidate to eliminate conversions without lowering accumulation precision; actual application ISA needs capture |
| FP16 dot to F32, `v_dot2_f32_f16` / `v_dot2c_f32_f16` | ACO can encode the family; PS5 mixed-float-dot extension is gated off by the acceleration flag | Not available as an accepted acceleration path. No independent positive PS5 arithmetic proof found |
| INT8 storage / integer operations | Vulkan/NIR support; integer dot API can be lowered | Useful compact representation; API support is distinct from accelerated integer dots |
| `v_dot4_*8`, `v_dot2_*16`, `v_dot8_*4` | Common accelerated-dot flag false. Upstream `v_dot4_u32_u8` use failed its graphics calculation | Do not enable as a group. Other signedness/width variants are unverified individually, not presumed working |
| Q4 quantized weights | Existing application execution | Bit extraction, block scales, conversion, and floating-point MAC; Q4 does not establish native INT4 dot or tensor hardware |
| BF16 / FP8 arithmetic | No exposed BF16/FP8 matrix path for this PS5 profile | A storage encoding or software conversion does not prove native arithmetic throughput |
| MFMA / WMMA / cooperative matrices | PS5 profile does not expose cooperative matrices; RADV requires GFX11+ for that feature here | No supported CDNA MFMA or RDNA3 WMMA execution route; do not promise tensor-core-like performance |
| Wave32 / Wave64 | Source selection paths and upstream subgroup tests; basic downstream compute exercised | Measure shape-dependent latency, reduction cost, and occupancy; Wave32 is not an unconditional 2x multiplier |
| DPP / permute / shuffle | ACO lane-operation lowering exists | Reductions and broadcasts can reduce LDS use; subgroup operation semantics, active masks, and actual ISA must match |
| LDS | Modeled API limit 65,536 bytes per workgroup | Tile reuse and local reductions; usable occupancy is also bounded by VGPRs, workgroup count, and barriers |
| Global-to-LDS / asynchronous copy instruction variants | No PS5 AI-path proof established in this review | Start with ordinary supported loads and LDS stores; do not import later-generation asynchronous-copy assumptions |
| GPU timestamps | Previous downstream queue reports 64 valid bits and 10 ns period | Timing evidence only; not a GPU busy, DRAM-counter, or stable-clock measurement |

Source anchors: [compiler traits](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/ac_gpu_info.c#L314),
[NIR options](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/nir/ac_nir.c#L18),
[ACO ALU selection](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/instruction_selection/aco_select_nir_alu.cpp#L2023),
[ACO conversion/operand optimization](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp#L1289),
[feature conditions](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c#L218).

The upstream negative integer-dot observation concerns NGG workgroup repacking:
substituting its existing non-dot fallback restored expected output. It is not
a standalone throughput measurement or a proof that every dot encoding faults.
Keep the current fallback and capability restrictions.
[Original upstream observation](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-26--the-integer-dot-product-instructions-do-not-compute)

### FP16 accumulation is a separate quality policy

For `acc = fma(float(a_half), float(b_half), acc)`, with `acc` FP32,
conversion folding is an attractive compiler investigation. A mixed FMA can
consume half inputs directly if rounding, denormal, signed-zero, NaN, and
contraction semantics permit it. Existing ACO support means the first task is
to identify a missed pattern in real ISA, not assume a missing optimization.
If the compiler already emits the best sequence, close that experiment.

Packed-half FMA instead updates half-precision accumulators. It must not replace
an F32 reduction automatically. The retained MOSS FP16-accumulation experiment
failed 41 of 153 checks, with maximum absolute error 0.0947755. Keep its F32
accumulation policy. A separately approved kernel may use an explicitly bounded
half partial sum, but that changes numerical behavior and needs its own quality
qualification; it is not a transparent driver optimization.
[Existing precision evidence](evidence/ps5-ai-gpu-research-20261021.json)

### Wave and LDS tuning

The general RDNA model supports Wave32/64, executes a full Wave64 vector
operation in two SIMD32 halves, and describes 128 KiB LDS per WGP with a 64 KiB
per-workgroup allocation limit. These are architecture references, not measured
PS5 LDS bank throughput or occupancy. Sweep layout/stride empirically rather
than treating a desktop bank-conflict formula as PS5 proof.
[AMD RDNA 2 ISA, sections 2.1 and 2.3](https://docs.amd.com/v/u/en-US/rdna2-shader-instruction-set-architecture)

The pinned RADV source defaults compute to Wave64 unless another valid selection
applies. Small workgroups, required subgroup-size requests, and stage rules can
alter the generated wave size. MOSS's printed RDNA warp32 label is not proof of
the shader executable's subgroup size. Record pipeline executable properties
and disassembly, not just an application heuristic or environment variable.
[RADV stage selection](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c#L366),
[RADV defaults](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c#L2808),
[Vulkan executable subgroup property](https://docs.vulkan.org/refpages/latest/refpages/source/VkPipelineExecutablePropertiesKHR.html)

For a hypothetical double-buffered FP16 GEMM tile, `BM=64`, `BN=64`, `BK=32`,
input LDS is `2 * (BM*BK + BK*BN) * 2 = 16,384 bytes`, before padding, epilogues,
and other shared state. This is a feasible sizing example, not an optimal PS5
tile. Sweep 64/128/256 invocation workgroups, both allowed wave sizes, LDS
padding, register tile size, and one/two buffering stages independently.
Keep subgroup-visible behavior fixed. A driver cannot change a shader's LDS
layout or declared workgroup geometry without preserving its semantics.

## 4. Memory, cache control, DMA, and special hardware

```mermaid
flowchart TD
  APP[Image or LLM Vulkan client] --> SPV[SPIR-V and pipeline specialization]
  SPV --> NIR[NIR and ACO with PS5 feature restrictions]
  NIR --> ISA[Validated shader ISA and resource metadata]
  APP --> RADV[RADV resources and Vulkan dependencies]
  ISA --> RADV
  RADV --> WIN[PS5 winsys and Direct mappings]
  WIN --> AGC[Existing AGC graphics-ring submission]
  AGC --> GPU[Custom GPU: vector ALUs, LDS, caches]
  CPU[Zen 2 CPU and CPU caches] <--> RAM[Shared GDDR6 physical memory]
  GPU <--> RAM
  IO[SSD and custom I/O hardware] --> RAM
  OPT[Independent compute or DMA route: unqualified] -.-> GPU
```

### Current memory and completion contract

The port exposes CPU-visible device-local memory over a shared physical pool.
Distinct reported heaps must not be added as independent physical capacity.
CPU virtual pointers, GPU addresses, Direct backing, and shader/table address
windows remain separate contracts. Preserve mapping alignment, ownership,
descriptor range, resource lifetime, and memory-type requirements.

The inspected CPU maintenance routine walks 64-byte cache lines with
`clflushopt` and orders them with `mfence`. Submission flushes command words.
The completion path emits `RELEASE_MEM` with cache writeback/invalidation before
the marker. Those operations establish visibility as well as completion.
Replacing them with a cheaper CPU fence or polling loop is not equivalent.
[CPU cache and submission implementation](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c#L176),
[completion and clock packets](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c#L314)

A future cache experiment should first measure bytes/ranges and dependency
classes. Consider redundant internal barriers, dirty command-range maintenance,
or preserving read-only tensor residency only where the native/Vulkan contract
allows it. Retain terminal visibility and CPU-readback guarantees. No blanket
removal of cache operations is proposed. Cache-line alignment and range tracking
are important because adjacent CPU/GPU users can share a line.

The current queue families ultimately submit through the same graphics ring.
Four logical compute queues do not establish four independently executing GPU
engines. Transfers on that route are also not proof of independent SDMA.
RADV has CP-DMA/copy machinery, but the chosen packet path must be traced for
the exact copy, alignment, size, and profile.
[Queue implementation](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c#L368),
[RADV CP-DMA implementation](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_cp_dma.c#L242)

### Dedicated blocks and their realistic AI value

| Facility | Public/source boundary | Useful scenario | Decision |
| --- | --- | --- | --- |
| GPU caches and shared GDDR6 | Existing shader/Direct path; actual PS5 cache capacities/hit rates not measured here | Weight reuse, coalesced loads, fewer intermediate writes | High priority through normal compiler/kernel/memory mechanisms |
| PS5 cache scrubbers / I/O coherency hardware | Architecture-presentation research lead; a primary transcript and usable control contract were not verified in this review | Streaming data without unnecessary cache disruption, if a supported interface exists | Unverified behavior/direct access here; do not invent registers or a Vulkan toggle |
| SSD I/O DMA and decompression | Sony documents custom storage and hardware decompression; this project's callable acceleration path is unproved | Cold model loading or out-of-core workloads, not resident matrix multiplication | Separate feasibility study; no assumed warm-generation benefit |
| CP-DMA | General RADV source exists; per-operation PS5 packet route needs tracing | Copy/fill, staging, readback | Compare supported copy implementations before adding a backend |
| Independent SDMA | No qualified PS5 queue/control route established | Copy/compute overlap where critical path and bandwidth permit | Low-priority research; not equivalent to SSD DMA or CP-DMA |
| Independent asynchronous Compute | Current port serializes work; native independent ownership and dependencies unqualified | Overlap independent work with spare GPU resources | High risk until dedicated queue, edge workgroups, visibility, and shutdown are proved |
| Ray/BVH acceleration | Public PS5 ray hardware and upstream traversal evidence | Geometric intersection tasks | No demonstrated mapping from GEMM/Attention to ray traversal; no AI speed estimate |
| Tempest audio hardware | Public specialized audio facility; no public general GEMM execution contract established | Audio processing through supported audio interfaces | Exclude as a general inference accelerator |
| Video/texture/display blocks | Separate fixed-function operations | Presentation, supported sampling, input/output processing | No replacement for exact tensor arithmetic or Q4 unpacking |

Public platform references: [The Road to PS5](https://www.youtube.com/watch?v=ph8LyNIT9sg)
is the official architecture presentation. Its primary transcript was not
obtained in this review; it is a follow-up reference, not inspected evidence
for exact cache-scrubber behavior or a callable interface. Sony separately describes hardware decompression
in its [Forspoken developer interview](https://blog.playstation.com/?p=374871).
The latter is game-loading evidence, not access or speed evidence for this fork.

Independent compute also needs an explicit review of gfx1013-related dispatch
hazards. Upstream mentions partial-threadgroup concerns from a different public
platform, not a verified fix for PS5. Do not inherit a BC-250 workaround or queue
teardown procedure without a console-specific contract and bounded tests.
[Upstream async-compute research boundary](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--main-1-ends-conditional-capture-from-a-geometry-shader)

## 5. What Vulkan, RADV, and ACO already use

| Layer / mechanism | Current finding | Remaining question |
| --- | --- | --- |
| Vulkan FP16/INT8 declarations | Arithmetic/storage APIs exist; exact features must be queried and enabled | Does each production pipeline actually use the intended type? |
| Vulkan integer dots | `shaderIntegerDotProduct=true` can coexist with all relevant accelerated properties false | Lowered instruction count and performance; never infer native dots from extension presence |
| Mixed-float dot extension | Extension exposure depends on the false PS5 accelerated-dot flag | No production dot2 route accepted |
| NIR half packing | 16-bit arithmetic and vec2 vectorization configured | Did legalization, indexing, or source shape prevent packing? |
| ACO instruction selection | Mixed FMA, packed ALU, lane operations, dot encodings exist in the compiler | Which are reachable and semantically valid for the PS5 profile and this SPIR-V? |
| ACO resource management | Register allocation, scheduling, spills, and hardware lowering already run | Missed conversion folding, live-range pressure, wait scheduling, and occupancy tradeoffs |
| Driver feature model | Selected GC 10.1.3 traits override the NAVI21 compatibility identity | Maintain proven exceptions; do not turn on an entire desktop feature family |
| Pipeline compilation/cache | Title-local Mesa cache path is configured; application VkPipelineCache is another layer | Persistence, hit rate, identity validation, and actual cold-path contribution |
| Submission | AGC used under RADV today | Bypass only helps if measured CPU/API cost is material |

The integer-dot API's acceleration properties are separate from functional API
support. [Khronos property definitions](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceShaderIntegerDotProductProperties.html)
and the pinned RADV property initialization support that distinction.

No production shader ISA dump is newly captured here. Consequently, the report
does not claim that MOSS GEMMs already emit mixed FMA, achieve packed throughput,
or lack a particular conversion. A future measurement manifest must include
SPIR-V digest, specialization values, final ISA, actual wave size, VGPR/SGPR
allocation, LDS bytes, scratch/spill bytes, and compile options. Capture pipeline
statistics/internal representations only through supported query/debug paths,
then time an otherwise identical uninstrumented pipeline.

## 6. Direct instructions and Sony AGC

The least disruptive route to a specific instruction is a legal SPIR-V/NIR
expression that ACO lowers correctly. Vulkan does not provide a general AMD
assembly escape hatch. A compiler experiment must preserve feature gates,
shader metadata, descriptor/user-data ABI, wave rules, scratch handling,
rounding, and synchronization. Do not patch compiled code bytes in an existing
application or claim that an assembler accepting an opcode proves hardware support.

The existing public SDK platform header declares the AGC functions exercised
by the upstream driver, including `sceAgcInit`, `sceAgcDriverSubmitDcb`, and
`sceAgcSuspendPoint`. This is a public open-source interface description of a
limited exercised path, not the proprietary Sony compute SDK or a complete
independent-compute interface.
[Pinned public AGC declarations](https://github.com/mihawk-99/PS5_PayloadSDK/blob/b83202be73e930050e00de0f1b4d9ec46c0391bf/platform/include/ps5platform/agc.h)

The inspected opengnm-psbc README **does advertise a PS5 target**. Its compiler
selects GFX10.3/NAVI21 and has a compute-container path. Its published hardware
validation example is PS4 vertex/fragment rendering. Those statements establish
a useful compiler reference, not PS5 native AGC compute interoperability or
GEMM performance. Review its target-resource constants, container metadata,
ABI, and PS5 feature exceptions before reuse. Do not dismiss it as PS4-only,
and do not treat a PS5 target flag as console qualification.
[Pinned project README](https://github.com/PS4-OpenGNM/opengnm-psbc/blob/a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92/README.md),
[target and container implementation](https://github.com/PS4-OpenGNM/opengnm-psbc/blob/a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92/libpsbc/psbc_compile.c#L493)

An eventual direct-AGC comparison must use the same accepted ISA, arithmetic,
workgroup geometry, resource placement, and work count as RADV. Start with
separate buffers and sequential exclusive execution; no undocumented sharing
of Vulkan objects. Measure host recording/submit/wait and GPU intervals
separately. Maintain the original Vulkan backend as the control and rollback.
Only pursue broader migration if that identical-kernel comparison identifies a
material critical-path saving. Existing MOSS evidence makes a large gain from
API bypass alone unlikely; section 8 quantifies the limitation.

Nonpublic SDKs, proprietary shader compilers, leaked code, undocumented firmware
changes, and access to unowned system queues are outside this design. Publicly
available declarations also need license/ABI review before incorporation.

## 7. Workload-specific use of shared improvements

| Workload / operation | First useful hardware mechanism | Correct improvement layer | Conditions and exclusions |
| --- | --- | --- | --- |
| WAI SDXL UNet / ControlNet GEMM or convolution | Reused tiles, vector loads, reduced register pressure | Shared ACO codegen; application/kernel tiling where source geometry must change | Existing historical path is FP32. Switching weights or arithmetic to FP16 is a separate precision comparison |
| MOSS DiT FFN / QKV / projection | FP16 inputs with F32 FMA, efficient Q4 extraction and reuse | ACO patterns plus GGML kernel/backend specialization | Compare against current per-GEMM predecode and existing fusion; do not count prior work again |
| Image Attention | Subgroup reduction, LDS reuse, fewer intermediate writes | ACO codegen and shape-specific kernel policy | Preserve stable softmax and F32 accumulation; fusion/layout changes are not automatic driver effects |
| LoRA / ControlNet conditioning | Stable read-only allocation, fewer repeated transforms/copies | Shared resource/cache handling; application reuse policy | Model identity and adapter settings remain fixed for driver A/B |
| LLM prompt prefill | Tiled quantized/F16 GEMM with reused activation tiles | Compiler and GGML Vulkan kernels | Report prompt length/batch and actual matrix shapes; separate from token decode |
| LLM token decode | Coalesced compressed-weight reads, fewer unpack/conversion operations, subgroup reduction | Compiler + quantized GEMV kernel; memory driver where copies are redundant | Often low arithmetic intensity, but actual bottleneck must be measured; no INT8-dot assumption |
| LLM KV cache / long context | Layout/stride locality, stable pools, efficient Attention | Allocation/synchronization driver plus backend cache policy | KV precision, GQA, context, and capacity are application contracts |
| Multiple PS5s | Independent device computation plus explicit data exchange | Distributed runtime/application | No shared cache, PCIe peer memory, or automatic inter-console fabric is established |

A shared compiler improvement benefits unchanged applications only if their
existing expressions contain the missed pattern. A new fused shader, tile
layout, dequantization cache, or KV format needs an explicit backend/application
change and independent branch. The winsys must not infer model semantics.

For Q4_0, 32 weights occupy 18 bytes including the half scale. Expanding the
whole block to F16 uses 64 bytes, about 3.56 times as much storage. On-the-fly
decode avoids that expanded buffer but can duplicate unpack work; per-GEMM
predecode improves reuse at a temporary-memory cost. Benchmark both at real
M/N/K and reuse counts. Do not replace the currently accepted strategy globally.
[GGML block definition](https://github.com/ggml-org/llama.cpp/blob/04f7226a2c12c7f382c545a6db5a034266aa53cb/ggml/src/ggml-common.h)

Unquantized KV capacity can be budgeted as
`2 * layers * tokens * kv_heads * head_dimension * bytes_per_element * batch`.
This counts K and V only; add padding, metadata, graph buffers, and other state.
A KV precision change requires quality tests and is not a driver-only speedup.

## 8. Measurements, bounds, and conditional estimates

### Existing results that must remain distinct

| Evidence | Retained value | Valid interpretation |
| --- | --- | --- |
| WAI-Illustrious-SDXL warm historical run | 117.599516 s, usually rounded to 117.600 s | WAI V16 / model v17.0, 1024x1024, 20 steps, Euler ancestral, CFG 5, seed 20261018, manga LoRA and OpenPose ControlNet strengths 1, loaded weights and cached conditioning |
| WAI reported graph wall intervals | UNet 76.812512 s; ControlNet 32.135005 s | Include waits; not exclusive GPU timestamps or a measured FLOP count |
| MOSS existing matched repeat | 44.839066 s | 1024x1024, 4 Euler steps, CFG 1, seed 20261020, fixed sigmas 1/0.910/0.717/0.024/0, combined rank-144 LoRA, F16 storage/F32 accumulation |
| Bounded common-driver MOSS A/B | Fixed-control median 44.851573 s; optional candidate median 44.839260 s | About 0.02745% lower than control; no practical full-image improvement; all 12 new images identical |
| Earlier MOSS profile, two DiT forwards | FFN 7.962438 s / 19.831548 s = 40.15%; Attention 5.039632 s = 25.41% | Historical operator fractions before later tuning; not current whole-generation fractions |
| One earlier MOSS driver-submit scope | 0.033984 s / 47.777175 s = about 0.0711% | Eliminating this scope entirely would save about 34 ms in that run, if other work were unchanged |
| Small LLM quality gate | GPU A/B exact; CPU-reference NRMSE 1.159915% against 1% limit | Existing failure blocks acceptance; exact A/B equality is not reference correctness |

Sources: [selected historical receipts](evidence/ps5-ai-gpu-research-20261021.json)
and [bounded driver qualification](experiments/submit-wait-qualification.md).
WAI and MOSS are different workloads. Their times must not be compared as a
speedup, and a changed sampler, precision, shader, or conditioning state is not
a driver-only A/B. The optional idle completion fast path remains default off
and unadopted. This research does not change that decision.

### Arithmetic and bandwidth ceilings

Using the public peak clock and a general RDNA FP32 throughput model:

`36 CUs * 64 lanes/CU * 2 FLOP/FMA * 2.23 GHz = 10.27584 TFLOP/s`.

An ideal double-rate packed-FP16 model would be 20.55168 TFLOP/s **only for
eligible half-result arithmetic**, before clocks, instruction mix, dependencies,
memory, and occupancy. It is not an FP16-input/F32-accumulation GEMM rating.
Mixed FMA computes one F32 result. No numerical PS5 INT8/INT4 TOPS rating is
assigned because accelerated dots are not established.
[General RDNA execution/packed-math reference](https://gpuopen.com/wp-content/uploads/2019/08/RDNA_Architecture_public.pdf)

The nominal FP32 roofline crossover is `10.27584e12 / 448e9 = 22.94 FLOP/byte`.
Use `min(measured compute ceiling, measured bandwidth * arithmetic intensity)`
for subsequent estimates. Neither the public ceiling nor the total image time
provides measured GPU utilization. For GEMM report `2*M*N*K / GPU_seconds`, with
alpha/beta/epilogue work stated separately. For quantized kernels, label this
as dense-equivalent FLOP/s and report decode/scaling costs separately.

Example decode bound: reading 4 GiB of weights once per generated token at the
nominal 448 GB/s takes at least 9.59 ms, an ideal ceiling of about 104 tokens/s.
This is a hypothetical bandwidth-only limit, not an estimate for any measured
PS5 LLM. Activations, KV reads/writes, scales, non-matmul work, CPU work, cache
effects, and lower sustainable bandwidth all change it.

### Effect calculations and uncertainty

For disjoint affected runtime fraction `f` and local speed factor `r`,
`T_new = T_old * ((1-f) + f/r)`. Measure `f` again on the current artifact.
The following are sensitivity examples, not forecasts or additive gains:

| Assumption | Calculated total reduction | Limit |
| --- | --- | --- |
| Current whole-generation fraction 40.15%, affected kernels 1.20x faster | 6.69%; 44.839066 s would become about 41.839 s | 40.15% is borrowed from an older DiT-only profile, so the scenario is not a current MOSS prediction |
| Whole-generation affected fraction 25.41%, local 1.20x faster | 4.24%; about 42.940 s from the same reference | Same profile-boundary problem; not additive with shared GEMM savings |
| Copy/synchronization is 5% of total and half is removed | 2.5% total reduction | Hypothetical fraction; current critical-path copy/cache cost unknown |
| Isolated pipeline creation consumes C seconds and persistent cache removes fraction h | Cold saving at most h*C seconds | Steady-state warm gain is zero when pipelines are already resident |
| Eliminate the previously measured submit-call scope | About 0.0711% for that older run | Does not bound all driver work; fence-wait wall time includes GPU work and cannot be removed as CPU overhead |

No generic 2x/5x/10x inference claim is supported. Compiler/kernel gains could
be zero if the current pipeline is already efficient, or negative if extra LDS,
registers, conversions, or bandwidth contention outweigh saved instructions.

## 9. Five prioritized implementation candidates

P0 is the prerequisite evidence stage in section 10. P1/P2 rank development
after that stage; targets below are proposed adoption thresholds, not promised
effects. Preserve one independent factor per branch and the same control.

| ID / priority / feasibility | Target and proposed change | Expected effect and basis | Difficulty / risk | Validation and adoption / withdrawal |
| --- | --- | --- | --- | --- |
| H1 / P1 / medium | **Shared ACO/NIR:** audit and improve FP16-input/F32-accumulation conversion folding into mixed FMA; avoid redundant pack/unpack and extended live ranges | Fewer conversions/instructions where a missed pattern exists; no new arithmetic-unit peak. Whole gain uses measured affected fraction and Amdahl's formula | Medium-high; rounding, denorm, contraction, register pressure, cross-client regressions | Same SPIR-V and numeric policy; minimal mixed-FMA/GEMM reference plus final ISA. Adopt only with at least 5% target-kernel median reduction, justified statistical evidence, and all quality/tail gates. Close if ACO already emits the sequence or gain is noise |
| H2 / P1 / high for bounded tuning, optimal values unverified | **Shared compiler/pipeline policy:** evaluate Wave32/64, scheduling, VGPR live ranges and buffer-scratch spills. Use kernel-local LDS/tile variants only as a separately labeled backend factor | Higher useful occupancy or fewer stalls/spills; can help GEMM and Attention. No fixed percentage until current ISA/resources and shape timings exist | Medium-high; subgroup semantics, register-allocation cliffs, bank conflicts, rare hazards | Sweep one variable at a time with 64/128/256 workgroups and valid subgroup requirements. At least 5% kernel improvement, no previously passing shape or client regression beyond declared limits. Retain original wave/tile/profile on loss |
| H3 / P1 / medium | **Shared codegen plus explicitly separate GGML kernel work:** vectorized Q4 loads, efficient extraction/scaling, reuse within tile, F32 reductions. Compare fused decode with current per-GEMM predecode | Less repeated traffic/unpacking; especially relevant to LLM decode and quantized DiT. Reduced bytes or instructions must be shown, not an INT8-dot throughput claim | High; block boundaries, signedness, misalignment, precision, temporary-memory growth | Q4_0 first, then each actual format independently; prefill and decode separately. Require at least 5% target-op and 3% end-to-end reduction, exact integer unpack, reference quality, and no pool-capacity regression. Reject blanket whole-model expansion or failed quality |
| H4 / P2 / medium | **Shared RADV/winsys:** trace copy packets, redundant internal dependencies and cache-maintenance ranges; reduce unnecessary work while retaining required visibility | Can reduce data movement and CPU cost when measured on the critical path. A 5%-of-total component halved gives only 2.5% total in the example above | High; stale reads, cross-queue visibility, resource reuse, tail latency, firmware differences | Coherent/noncoherent mapped tests, disjoint/overlapping ranges, copy/compute/CPU-readback chains, concurrent host use, normal close. At least 3% total or a separately justified capacity/startup benefit, exact outputs, unchanged completion contract. Revert on any visibility/lifetime failure |
| H5 / P2 / high | **Shared pipeline/cache infrastructure:** persistent supported pipeline cache and fixed-profile compilation identity; retain pipeline/descriptor reuse | Reduces repeated compilation/startup. Estimate from measured pipeline-creation time and hit rate; no warm arithmetic gain claimed | Medium; invalidation, stale native ABI, unwritable paths, cache corruption | Separate empty-cache, disk-warm/process-cold, pipeline-resident runs. Verify cache UUID/driver/shader/specialization identity, cold time and hit rate, invalid-cache recovery. Adopt only for reproducible cold savings, with warm latency/quality unchanged; revert to compile-on-demand on mismatch |

For H1/H2, a shader-source/layout change is a kernel experiment, even if the
reason is a compiler limitation. Keep that arm separate from the unchanged
SPIR-V compiler arm. For H3, generic extraction/vectorization can belong in ACO,
but a model-aware decoded-weight cache belongs in GGML/application code.

H1 and H2 are the first shared-driver development choices. H3 is the most
promising adjacent kernel investigation when profiling shows unpack/reload
cost; it is not authorization to expand the current driver task into an
application rewrite. H4 and H5 follow demonstrated critical-path evidence.

Proposed independent branch names are `experiment/hw-mixed-fma` (H1),
`experiment/hw-wave-resources` (H2), `experiment/hw-q4-loads` (H3),
`experiment/hw-coherency-ranges` (H4), and `experiment/hw-pipeline-cache` (H5).
Those names were proposed at the research stage and have since been created
for independent follow-on development; the compiler report records each actual
change, test and disposition. Freeze one common control artifact; split compiler
and kernel arms further when both are needed. Branch existence is not acceptance.

### Deferred or rejected approaches

| Candidate | Feasibility / effect / difficulty / risk | Revisit condition |
| --- | --- | --- |
| Enable accelerated dot flag or force dot2/dot4/dot8 | Low/unverified; no credible speed estimate; high correctness risk with existing negative evidence | New independent positive PS5 evidence for the exact opcode/semantics, then an isolated diagnostic; never enable the family globally |
| Switch all ACO compilation to gfx1013 | Unverified benefit; high difficulty and rare hazard/ABI risk | Complete target-difference inventory and independently qualified instruction/workaround changes |
| Global FP16 accumulation | Implementable but current quality evidence failed; likely incompatible with required policy | Separate explicit quality policy and passing model/operator coverage; no automatic adoption |
| Direct AGC backend | Limited public path feasible as research; identical-kernel arithmetic gain zero by itself; high integration cost | Host/API overhead or missing supported operation is material and a public ABI is sufficient |
| Independent compute / SDMA | Native route and stability unverified; benefit requires independent work and spare resources; high difficulty/risk | Qualified ownership/submit/signal/wait/teardown, edge workgroups, and actual overlap; reject if shared-bandwidth contention erases gain |
| SSD decompression / cache-scrubber control | Public hardware description exists; usable open interface and data format unproved; high integration/licensing cost | Out-of-core or cold-load critical path demonstrated, lawful public interface available, useful throughput measured |
| ROCm/HIP or CUDA compatibility | No native PS5 runtime established; replacing the runtime does not add GPU matrix units; very high port cost | A separate source-asset reuse/business case, with public OS/runtime contracts; see the [platform comparison](ps5_ai_gpu_optimization_spec.md#4-execution-platform-comparison) |
| Ray/audio/video engines for GEMM | No established exact-arithmetic mapping or general callable contract | A concrete public mapping with numerical equivalence and throughput evidence; otherwise do not implement |

## 10. Future verification specification

These are future test designs, not tests performed by this research. Use the
existing [experiment structure](experiments/README.md) and [minimal fixture
guide](../benchmarks/vulkan_minimal/README.md). No CI is authorized. Native runs
require their own bounded development scope and a known idle GPU owner.

### Stage 0: inventory and host-only checks

Record console family/revision and firmware, Mesa/SDK/application revisions,
static archive and SELF digests, shader/specialization digests, allocator
policy, feature chain, queue properties, cache UUID, and actual selected
executable wave size. Do not publish private identifiers or raw inputs.

Query FP16/INT8 storage and arithmetic features, integer-dot acceleration
properties, subgroup size/control/operations/stages, LDS limit, timestamp
properties, memory types/budgets, and relevant pipeline-inspection support.
Query extension presence before chaining its structures and enable only supported
features. A source constant is not a replacement for this runtime manifest.

Compile existing/legal SPIR-V offline, capture NIR/ACO/final ISA and resources,
and compare identical shaders across candidate/control. Assert retained PS5
restrictions and absence of forbidden opcodes. Classify each unknown instruction
as unsupported by profile, known negative, or genuinely unverified. Successful
assembly alone does not advance it to supported.

### Stage 1: minimal arithmetic and instruction correctness

| Fixture | Conditions / reference | Required result |
| --- | --- | --- |
| F32 scalar FMA and vector GEMM | Deterministic signed/power-of-two/random inputs; M/N/K 16, 31, 32, 33, 64, 127, 128, 256, 1024, 2048 as memory permits | Exact small representable cases; compare full output with FP64 host reference and identical FMA/rounding contract |
| FP16-input/F32-accumulation | Isolate conversion+FMA and supported mixed-FMA lowering; include cancellation, zeros, subnormals, infinities/NaNs with declared Vulkan float modes | Preserve supported float controls and intended F32 result; no silent packed-half accumulation |
| Packed-half arithmetic | Separate explicitly F16-accumulating kernel and matching reference | Prove that instruction's result semantics only; no permission to change model precision |
| INT8 / packed integer-dot API | Exact signed/unsigned, saturation/overflow and lane-order cases, lowered using the accepted profile | Exact integer outputs; show final fallback ISA and report acceleration false |
| Q4_0 decode/reduction | All nibble values, positive/negative scales, block/row boundaries, aligned and permitted unaligned cases | Exact extraction; F32 reference reductions with predeclared tolerance |
| Subgroup/LDS | Wave32/64 where permitted; 1/2/multiple waves, tails, masks, padding, broadcasts/reductions | Correct subgroup IDs and all output lanes; no barrier divergence or invalid cross-wave assumptions |

For a genuinely unverified opcode, first establish a public target/encoding
basis and a valid shader/ABI route. If that basis is missing or the exact path
is already known to fail, stop at offline analysis. A later separately
authorized diagnostic would compare one opcode against an accepted reference
in a bounded normal compute title, use initialized buffers/canaries, ordinary
dispatch and a completion fence, and inspect every result before timing.
Test operand halves, signedness, masks, edge values, and both legal wave modes.
Do not force an unknown opcode through production feature gates, replay known
faulting indirect-buffer paths, deliberately cause hangs, or retry ambiguous
completion. Retain in-flight resources for ordinary OS title closure on failure.

### Stage 2: throughput, locality, and overhead

Use actual captured workload shapes in addition to the synthetic grid. For
GEMM state layout/transposition, batch, M/N/K, data/accumulator/output types,
alpha/beta, tile, LDS, wave, and epilogue. Separate dependent-instruction latency
from throughput with independent accumulators. Prevent constant folding and
dead-code elimination through initialized input and verified readback.

Measure global read/write/copy/fill, LDS stride/reuse, and dispatch/synchronization
separately. Use working sets that sweep cache-sized through large resident
buffers, within application capacity. Define logical byte counting: copy has
one read plus one write; triad has two reads plus one write. Logical effective
bandwidth is not a DRAM-counter measurement, and cache-resident results can
exceed the nominal DRAM bandwidth without contradicting it.

Record CPU allocation, command recording, compile, submit, wait, and readback
wall time separately from GPU intervals. Overlapping intervals must not be
added. Keep timestamp instrumentation from creating extra submits/waits or
serializing the work it is meant to measure.

### Stage 3: controlled application regression

Start with the minimal title, then MOSS, WAI, and the small LLM, followed by a
production-representative LLM only after earlier gates pass. For a driver-only
comparison retain identical application objects, shaders, weights, tokenizer,
precision, allocator, request/conditioning cache, sampler, seed, steps, adapter,
context, batch, and workgroup policy. Relink only the pinned driver/compiler
arm and record every archive member difference.

MOSS must compare against the existing 44.839066-second conditions and a fresh
matched control, not a slower historical shader version. WAI must reproduce the
117.599516-second conditions before attributing a delta to this driver. Keep
the old observations immutable; a new baseline is a separately identified run.

For LLM, use fixed token IDs, prompt lengths 32/128/512 and larger qualified
contexts, then fixed 128-token decode where capacity permits. Report prompt
tokens/s, decode tokens/s, first-token latency, each token's latency, and actual
GPU layer/node offload. Report teacher-forced full logits against the CPU
reference so divergent token choices do not obscure arithmetic comparisons.

### Timing, cache, quality, and stability gates

| Area | Required method / proposed acceptance |
| --- | --- |
| Repetitions | At least five independent alternating AB/BA launch pairs; at least one discarded warm-up and five measured warm repeats per arm per launch. Increase samples if confidence is inconclusive |
| Cold/warm conditions | Separate empty experimental cache, disk-warm/process-cold, and live-pipeline/model-warm conditions. Preserve production caches; do not delete them to manufacture a cold run |
| Timestamp reliability | Re-query valid bits/period, use 64-bit results after successful completion, mask/wrap correctly, check monotonicity and availability, and calibrate repeat lengths against CPU wall time |
| Timing resolution | Aim for at least 1 ms batched GPU intervals with identical dispatch count; report timestamp/query overhead independently. The nominal 10 ns tick is not a 10 ns accuracy guarantee |
| Statistical claim | Report per-launch medians, paired deltas, p95/p99, dispersion and a predeclared 95% confidence interval over independent launch pairs. More samples are required if a 3-5% target is not distinguishable from noise |
| CPU/GPU clocks | Fixed power state/counters are not exposed in this path. Match warm-up, workload ordering and thermal state; record available observations and residual uncertainty, not invented clock/utilization values |
| Driver-only correctness | Exact full tensor/image A/B equality where the computation is unchanged, plus CPU/reference correctness. Prior failed LLM NRMSE acceptance remains failed until resolved; do not relax 1% after observing data |
| Numerical experiments | Predeclare max-absolute/relative error, NRMSE and cosine per operator, reference modes, and model quality thresholds. Use fixed multi-input image suites and full LLM logits; a single PNG hash or top-1 token is insufficient |
| Memory | Reserved/live/peak Direct bytes, largest free extent, allocation failures, scratch/temp buffers, and post-warm growth. No capacity loss or unexplained growth accepted |
| Stability | Bounded 30-minute per-arm stress first, zero incorrect results/device loss/timeouts/lifetime faults, then separately scheduled longer runs only if required. Existing soaks do not qualify a new opcode or queue |
| Regression limit | No correctness failures; no credible p95 regression above 5% on any declared client/shape, and no unexplained larger tail outlier. Strict tail acceptance needs more samples than a median-only result |

## 11. Implementation roadmap and rollback

| Phase | Deliverable / success criterion | Rollback / stop criterion |
| --- | --- | --- |
| R0: this research | English specification, pinned source links, evidence distinctions, five ranked candidates; offline documentation checks only | No runtime change to roll back; correct any unsupported claim before publication |
| R1: observation foundation | Model-independent capability/ISA/resource manifest; valid timestamp accounting and references; no added inference behavior | Remove optional instrumentation if it changes scheduling materially or exceeds 1% overhead; use coarse measurements |
| R2: H1 and H2 independently | Each branch changes one compiler/resource factor and passes minimal correctness, useful shape speed, and regression gates | Restore original compiler/profile/archive on any precision, subgroup, hazard, tail, or performance failure |
| R3: H3 separately scoped | Quantized compiler pattern or kernel arm, clearly labeled; at least 3% matched workload gain and all reference/capacity gates | Restore existing per-GEMM predecode/kernel; retain old weights/precision and reject failed formats individually |
| R4: H4 or H5 by measured need | H4 proves native visibility/lifetime plus useful critical-path gain; H5 proves cache validity/recovery and cold savings | Original cache/barrier/copy policy or compile-on-demand remains available; quarantine experimental cache namespace |
| R5: optional AGC/independent queues | Public ABI audit, identical-kernel correctness, real overlap/critical-path gain, safe normal shutdown | Keep Vulkan single-ring fallback; no migration or queue rollout without all gates |

Before any future native experiment, save the original application, identify
one idle GPU owner, and use normal registered-title launch/shutdown. Never
overlap GPU titles or release resources before proven completion. Restore the
original artifact and verify normal service/owner/idle state afterward. Unknown
completion is a failure requiring ordinary title closure, not force-kill,
manual GPU reset, firmware changes, or speculative retries.

All candidates start default off on independent branches. Published history,
baselines, licenses, existing models, and measurement receipts remain intact.
Successful host compilation, successful console execution, numerical acceptance,
and a useful inference speedup are four separate milestones. No stage authorizes
CI or GitHub Actions.

## Shared-driver integration scope

The [integration contract](driver_integration_contract.md)
defines standalone driver benefit and non-regression as source-merge criteria.
MOSS whole-image speed is not required. Main integrates selectable compiler/
completion mechanisms; independent branches preserve each experiment and
remaining full-client, cache-identity and tail limitations stay explicit.
