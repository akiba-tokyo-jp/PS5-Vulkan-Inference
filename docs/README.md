# Documentation index

PS5 Vulkan Inference is an unofficial downstream derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The maintained
English pages distinguish downstream implementation/results from inherited
upstream references. Full original narratives remain accessible through their
pinned source links and retained Git history; raw captures and measured values
are not rewritten as new evidence.

## Start here

- [Project README](../README.md): purpose, branches, current results, and limits.
- [Upstream provenance](../UPSTREAM.md): original authors, input pins, and licenses.
- [Downstream scope](../DOWNSTREAM.md): layer boundaries and operating rules.
- [Current status](VULKAN_PROBE_ACTIVE.md): completed gates and remaining scope.
- [Driver architecture review](ps5_driver_architecture_review.md): 51 source,
  hardware and historical-design candidates, including subsystem replacements,
  priorities, offline evidence, adoption and rollback criteria.
- [Complete offline development coverage](experiments/driver-development-offline-coverage-20261023.md):
  all 51 candidate dispositions, independent branches, source changes, PC evidence
  and the unperformed native gate.
- [Remaining 27-candidate PC follow-up](experiments/pc-remaining-work-20261023.md):
  subsequent executable implementations, independent correction branches,
  complete-archive and selectable-profile checks, and precise native boundaries.
- [Offline integration recipes](experiments/offline-development-integration.md):
  selectable combined candidates, ABI 3, exact two-stage cache binding and rollback.
- [AI specification](ps5_ai_gpu_optimization_spec.md): architecture, features,
  alternatives, proposals, estimates, benchmarks, and rollback.
- [GPU hardware and instruction study](ps5_gpu_hardware_optimization.md): PS5
  versus desktop RDNA, arithmetic and memory evidence, AGC feasibility, and
  five prioritized improvements with future verification gates.
- [Compiler qualification](experiments/hardware-compiler-qualification.md): H1/H3
  implementations, minimal ISA/numeric results, MOSS/LLM comparisons and limits.
- [Combined compiler](experiments/hardware-combined.md): requested composition,
  longer measurement batches and client-specific applicability.
- [Experiment guide](experiments/README.md): immutable baselines and acceptance.
- [Measured qualification](experiments/submit-wait-qualification.md): minimal,
  continuous, MOSS, LLM, failed gates, and restoration evidence.

## Read implementation guides on the matching branch

Main carries documentation and selected data. Native completion patches and
runners are on `experiment/ai-submit-wait-qualification`; the separate correctness
patch is on `fix/ps5-completion-snapshot`. Hardware compiler infrastructure and
independent candidates are on `experiment/hw-validation`, `experiment/hw-mixed-fma`
and `experiment/hw-q4-loads`. Their guides explicitly link source.
A documentation page does not enable an implementation or qualify all planned
branches. GitHub Actions and every other CI remain prohibited.

## Complete page catalog

| Page | Role |
| --- | --- |
| [Driver architecture review](ps5_driver_architecture_review.md) | Current source audit and replacement-level improvement backlog |
| [Architecture candidate inventory](experiments/driver-architecture-review-20261022.json) | 51 candidates, source hashes, CPU-only results and 19-branch reconciliation |
| [PS5 GPU hardware and instruction optimization research](ps5_gpu_hardware_optimization.md) | Downstream research and implementation specification |
| [Shared compiler qualification](experiments/hardware-compiler-qualification.md) | Downstream implementation and bounded evidence |
| [Half selection transform](experiments/hardware-mixed-fma.md) | H1 source/reproduction and limits |
| [Late invariant addressing](experiments/hardware-q4-loads.md) | H3 compiler source/reproduction and limits |
| [Combined compiler](experiments/hardware-combined.md) | Separate composition and client measurements |
| [Wave/resource decision](experiments/hardware-wave-resources.md) | H2 measured policy decision |
| [Copy/coherency decision](experiments/hardware-coherency-ranges.md) | H4 critical-path and correctness gates |
| [Pipeline/cache decision](experiments/hardware-pipeline-cache.md) | H5 isolation and deferred rollout |
| [Minimal hardware fixture](../benchmarks/hardware_optimization/README.md) | Bounded ISA/numeric/timing fixture |
| [Instructions for this downstream repository](../AGENTS.md) | Maintained downstream guide |
| [Contributing to the downstream driver work](../CONTRIBUTING.md) | Maintained downstream guide |
| [Downstream scope and maintenance](../DOWNSTREAM.md) | Maintained downstream guide |
| [Attribution and component notices](../NOTICE.md) | Maintained downstream guide |
| [PS5 Vulkan Inference](../README.md) | Maintained downstream guide |
| [Upstream provenance and attribution](../UPSTREAM.md) | Maintained downstream guide |
| [Native LLM regression fixture](../benchmarks/llm_vulkan_qualification/README.md) | Downstream implementation/evidence guide |
| [External MOSS driver regression](../benchmarks/moss_driver_qualification/README.md) | Downstream implementation/evidence guide |
| [Minimal model-independent Vulkan fixture](../benchmarks/vulkan_minimal/README.md) | Maintained downstream guide |
| [Extended native Vulkan qualification](../benchmarks/vulkan_qualification/README.md) | Downstream implementation/evidence guide |
| [Native AGC entry-point reference](AGC_ENTRY_POINTS.md) | Inherited upstream reference |
| [Public AGC research references](AGC_UPSTREAM_NOTES.md) | Inherited upstream reference |
| [Barycentric features and the PS5 compatibility profile](BARYCENTRIC_GFX101.md) | Inherited upstream reference |
| [Historical platform blockers](BLOCKERS.md) | Inherited upstream reference |
| [Configuration and experiment manifests](CONFIGURATION.md) | Inherited upstream reference |
| [Vulkan conformance evidence boundaries](CTS.md) | Inherited upstream reference |
| [Interpreting historical CTS gaps](CTS_GAPS.md) | Inherited upstream reference |
| [Bounded native deployment and restoration](DEPLOYMENT.md) | Inherited upstream reference |
| [Optional native filesystem packages](FFPKG.md) | Inherited upstream reference |
| [Getting started with the downstream sources](GETTING_STARTED.md) | Inherited upstream reference |
| [Hardware findings and inherited invariants](HARDWARE_FINDINGS.md) | Inherited upstream reference |
| [Inherited LRPS2 compatibility cases](LRPS2_GAPS.md) | Inherited upstream reference |
| [Milestone 5A: inherited shader-compiler record](M5_PHASE_A.md) | Inherited upstream reference |
| [Milestone 5B: inherited Vulkan-runtime record](M5_PHASE_B.md) | Inherited upstream reference |
| [Milestone 5C: inherited graphics progression](M5_PHASE_C.md) | Inherited upstream reference |
| [Inherited milestone-5 implementation reference](M5_REFERENCE.md) | Inherited upstream reference |
| [Native cross-build and ELF tooling](NATIVE_TOOLING.md) | Inherited upstream reference |
| [Optional PacBrew dependency path](PACBREW.md) | Inherited upstream reference |
| [Native platform boundaries](PLATFORM_NOTES.md) | Inherited upstream reference |
| [Inherited presentation assets](PRESENTATION_ASSETS.md) | Inherited upstream reference |
| [Inherited hardware-probe milestones](PROBE_MILESTONES.md) | Inherited upstream reference |
| [Inherited geometry-shader compute lowering](RADV_GS_COMPUTE.md) | Inherited upstream reference |
| [Inherited PS5 RADV port history](RADV_PHASE.md) | Inherited upstream reference |
| [Manual workflow recipes](RECIPES.md) | Inherited upstream reference |
| [Inherited graphics request and response record](REQUESTS_RESPONSE.md) | Inherited upstream reference |
| [Generated native runtime shim](RUNTIME_SHIM.md) | Inherited upstream reference |
| [Manual validation and evidence review](TESTING.md) | Inherited upstream reference |
| [Troubleshooting shared-driver experiments](TROUBLESHOOTING.md) | Inherited upstream reference |
| [Inherited Vulkan format audit](V0_FORMATS_AUDIT.md) | Inherited upstream reference |
| [Inherited Vulkan version roadmap](VULKAN_1_4_PLAN.md) | Inherited upstream reference |
| [Current downstream status](VULKAN_PROBE_ACTIVE.md) | Maintained downstream guide |
| [Driver validation principles](VULKAN_PROBE_PLAN.md) | Maintained downstream guide |
| [Completion snapshot correctness fix](driver_completion_snapshot_fix.md) | Downstream implementation/evidence guide |
| [Independent driver experiments](experiments/README.md) | Maintained downstream guide |
| [Downstream completion-driver qualification](experiments/submit-wait-qualification.md) | Downstream implementation/evidence guide |
| [PS5 AI GPU and shared-driver optimization specification](ps5_ai_gpu_optimization_spec.md) | Maintained downstream guide |
| [Shared PS5 RADV completion patches](../driver/mesa/README.md) | Maintained downstream guide |
| [Fragment input locations](../evidence/fragment-inputs/README.md) | Attributed historical case/evidence guide |
| [R11 secondary recording](../golden/r11-secondary/README.md) | Attributed historical case/evidence guide |
| [R12 padded texture pitch](../golden/r12-pitch/README.md) | Attributed historical case/evidence guide |
| [R13 region upload records](../golden/r13-upload/README.md) | Attributed historical case/evidence guide |
| [R14](../golden/r14-indirect-stride/README.md) | Attributed historical case/evidence guide |
| [R15](../golden/r15-dynamic-pair/README.md) | Attributed historical case/evidence guide |
| [R16 initial candidate — failed](../golden/r16-mip-blit-before/README.md) | Attributed historical case/evidence guide |
| [R16 corrected mip tail](../golden/r16-mip-blit-corrected/README.md) | Attributed historical case/evidence guide |
| [R17 descriptor arrays](../golden/r17-descriptor-array/README.md) | Attributed historical case/evidence guide |
| [R20 baseline: invalid readback interpretation](../golden/r20-subpass-before/README.md) | Attributed historical case/evidence guide |
| [Shader cache cold probe](../golden/shader-cache-cold/README.md) | Attributed historical case/evidence guide |
| [Shader cache warm probe](../golden/shader-cache-warm/README.md) | Attributed historical case/evidence guide |
| [R13 upload metadata witness](../jobs/r13-upload/README.md) | Attributed historical case/evidence guide |
| [R14 single-draw indirect stride](../jobs/r14-indirect-stride/README.md) | Attributed historical case/evidence guide |
| [R15 independent dynamic uniform offsets](../jobs/r15-dynamic-pair/README.md) | Attributed historical case/evidence guide |
| [R16 water-texture mip blit — accepted on PS5](../jobs/r16-mip-blit/README.md) | Attributed historical case/evidence guide |
| [R17 sampled-image descriptor arrays](../jobs/r17-descriptor-array/README.md) | Attributed historical case/evidence guide |
| [R18 padded mip chains](../jobs/r18-padded-mips/README.md) | Attributed historical case/evidence guide |
| [R19: 32-bit indexed draws](../jobs/r19-index32/README.md) | Attributed historical case/evidence guide |
| [R20: measure both subpass attachments correctly](../jobs/r20-subpass/README.md) | Attributed historical case/evidence guide |
| [R21: measure vkQuake's queue cost](../jobs/r21-profile/README.md) | Attributed historical case/evidence guide |
| [R22: remove duplicate target cache evictions](../jobs/r22-target-flush/README.md) | Attributed historical case/evidence guide |
| [R23: swapchain image readback for vkQuake screenshots](../jobs/r23-display-readback/README.md) | Attributed historical case/evidence guide |
| [R25: depth state must end with the attachment](../jobs/r25-depth-detach/README.md) | Attributed historical case/evidence guide |
| [R26: sampler LOD bias used by vkQuake render scaling](../jobs/r26-lod-bias/README.md) | Attributed historical case/evidence guide |
| [R27: restore pipeline blend control](../jobs/r27-menu-alpha/README.md) | Attributed historical case/evidence guide |
| [R28: split CPU copies and synchronization out of queue timing](../jobs/r28-copy-profile/README.md) | Attributed historical case/evidence guide |
| [R29: common tile-address evaluation](../jobs/r29-tile-address/README.md) | Attributed historical case/evidence guide |
| [R31: separate application, submission, polling and presentation time](../jobs/r31-frame-profile/README.md) | Attributed historical case/evidence guide |
| [R33: what a vkBeginCommandBuffer spends its time on](../jobs/r33-begin-split/README.md) | Attributed historical case/evidence guide |
| [R37: flush colour targets only in memory the application has mapped](../jobs/r37-mapped-flush/README.md) | Attributed historical case/evidence guide |
| [R42: resample blits on several threads](../jobs/r42-parallel-blit/README.md) | Attributed historical case/evidence guide |
| [R43: a per-frame hitch report](../jobs/r43-hitch-recorder/README.md) | Attributed historical case/evidence guide |
| [R46: land the internal NIR shader cache](../jobs/r46-nir-cache/README.md) | Attributed historical case/evidence guide |
| [R47: one cache directory per driver build, readable, so titles can ship it](../jobs/r47-shipped-cache/README.md) | Attributed historical case/evidence guide |
| [R51: the driver selects 120 Hz, falls back to 60 Hz, and says which](../jobs/r51-output-mode/README.md) | Attributed historical case/evidence guide |
| [R53: one VideoOut per process, offered truthfully, kept across swapchains](../jobs/r53-output-retention/README.md) | Attributed historical case/evidence guide |
| [R57: clamp-to-border samplers and the three border colour types](../jobs/r57-border/README.md) | Attributed historical case/evidence guide |
| [R58: primitive restart on indexed triangle strips](../jobs/r58-restart/README.md) | Attributed historical case/evidence guide |
| [R59: gl_FragCoord's z and w in a fragment shader](../jobs/r59-fragcoord/README.md) | Attributed historical case/evidence guide |
| [R60: pixel stages larger than 20 KiB; submitting a refused command buffer](../jobs/r60-big/README.md) | Attributed historical case/evidence guide |
| [R61: a one-layer texture sampled through a 2D-array view](../jobs/r61-one-layer-array/README.md) | Attributed historical case/evidence guide |
| [R62: uniform buffers are byte ranges, not one 16-byte structure](../jobs/r62-uniform-index/README.md) | Attributed historical case/evidence guide |
| [R63: Dolphin's skinned vertex record](../jobs/r63-skinned/README.md) | Attributed historical case/evidence guide |
| [R64: primitive restart is state, and every change of it waits behind an event](../jobs/r64-restart-strips/README.md) | Attributed historical case/evidence guide |
| [R65: every submission starts with primitive restart off](../jobs/r65-restart-split/README.md) | Attributed historical case/evidence guide |
| [R66: uniform buffers bound their loads (OOB_SELECT raw)](../jobs/r66-uniform-bounds/README.md) | Attributed historical case/evidence guide |
| [R70: GPU barriers instead of submission splits](../jobs/r70-gpu-barrier/README.md) | Attributed historical case/evidence guide |
| [R71: dual-source blending](../jobs/r71-dual-source/README.md) | Attributed historical case/evidence guide |
| [R72: texel buffers of the 32-bit record count](../jobs/r72-texel-buffer-limit/README.md) | Attributed historical case/evidence guide |
| [R74: a swapchain has the images it asks for, up to five](../jobs/r74-swapchain-images/README.md) | Attributed historical case/evidence guide |
| [R78: two and eight samples, and every pixel's sample locations](../jobs/r78-sample-counts/README.md) | Attributed historical case/evidence guide |
| [R79: sampler LOD bias to +/-16](../jobs/r79-lod-bias-range/README.md) | Attributed historical case/evidence guide |
| [R81: VK_KHR_sampler_mirror_clamp_to_edge](../jobs/r81-mirror-clamp/README.md) | Attributed historical case/evidence guide |
| [R82: 16-bit UNORM colour targets](../jobs/r82-unorm16-targets/README.md) | Attributed historical case/evidence guide |
| [R83: both aspects of D32_SFLOAT_S8_UINT, sampled and copied](../jobs/r83-depth-stencil/README.md) | Attributed historical case/evidence guide |
| [R84: Vulkan 1.1](../jobs/r84-multiview/README.md) | Attributed historical case/evidence guide |
| [R85: the line width as dynamic state](../jobs/r85-line-width/README.md) | Attributed historical case/evidence guide |
| [R86: GPU-visible memory outside the 4 GiB address window](../jobs/r86-wide-memory/README.md) | Attributed historical case/evidence guide |
| [R87: the GPU memory ceiling](../jobs/r87-gpu-ceiling/README.md) | Attributed historical case/evidence guide |
| [R88: VkDeviceMemory outside the address window, and a 12 GiB heap](../jobs/r88-device-memory/README.md) | Attributed historical case/evidence guide |
| [R89: a non-indexed draw's first vertex, and a first instance](../jobs/r89-first-vertex-instance/README.md) | Attributed historical case/evidence guide |
| [R90: image clears on the GPU, and a step end that flushes every cache](../jobs/r90-gpu-image-clears/README.md) | Attributed historical case/evidence guide |
| [R91: the tiled colour maps, read off the GPU's own storage](../jobs/r91-tile-maps/README.md) | Attributed historical case/evidence guide |
| [R92: the output modes VideoOut takes](../jobs/r92-output-modes/README.md) | Attributed historical case/evidence guide |
| [R93: the device's tracked lists under a lock, and an output that is really 120 Hz](../jobs/r93-tracked-lists/README.md) | Attributed historical case/evidence guide |
| [R94: pipelines compile on several threads at once](../jobs/r94-parallel-compiles/README.md) | Attributed historical case/evidence guide |
| [R95: uploads into tiled images, a run at a time](../jobs/r95-tiled-upload-runs/README.md) | Attributed historical case/evidence guide |
| [Persistent shader cache](../jobs/shader-cache/README.md) | Attributed historical case/evidence guide |
| [Internal NIR shader caching — pending console validation](../parked/nir-shader-cache/README.md) | Attributed historical case/evidence guide |
| [R12 padded texture row pitch — historical parked candidate](../parked/r12-row-pitch/README.md) | Attributed historical case/evidence guide |
| [Inherited shader-package validation](../probes/SHADER_PACKAGES.md) | Inherited upstream reference |
| [Source-generated native runtime companion](../runtime/README.md) | Inherited upstream reference |
| [Inherited native build tools](../tooling/README.md) | Inherited upstream reference |
| [Optional shared graphics broker](../tooling/gpu-broker/README.md) | Inherited upstream reference |

The [probe text guide](../probes/README.txt) is also maintained in English.
[Documentation provenance](documentation-provenance.json) records the rewrite
inputs and evidence origin. This rewrite changes no driver/shader/application
code and performs no new native test. License text and runtime/evidence files
retain their original terms and bytes.

## Shared-driver integration scope

The [integration contract](driver_integration_contract.md)
defines standalone driver benefit and non-regression as source-merge criteria.
MOSS whole-image speed is not required. Main integrates selectable compiler/
completion mechanisms; independent branches preserve each experiment and
remaining full-client, cache-identity and tail limitations stay explicit.
