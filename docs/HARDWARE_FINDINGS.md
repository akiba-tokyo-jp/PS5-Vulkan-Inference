# Hardware findings and inherited invariants

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream ledger is the detailed source for historical PS5 GPU observations and their corrections. Treat each entry as revision-specific evidence. The console's custom AMD profile must not be replaced with unrestricted PC NAVI21 capabilities.

GPU-dereferenced tables require GPU-visible mapped backing. Shader-code/table 32-bit pointers have an address-window contract; descriptor-addressable ordinary device memory may lie outside that window. Capacity, addressability, and largest contiguous extent are separate questions.

Native command helpers and register state have measured conventions. Preserve pointer advancement, required event/barrier ordering, state reset between submissions, and the completion marker after actual work. Never substitute a presentation flip for compute completion.

CPU access to attachments must decode the measured tiled map for format, element size, mip, aspect, and sample count. Readback checkers must map the actual resource rather than substitute expected values. Failed or misinterpreted probes remain part of the evidence.

Preserve shader metadata, user-data tables, safe cache handling, descriptor bounds, ELF/RELRO alignment, and known unsupported paths. A PM4 INDIRECT_BUFFER path previously faulted title memory and is not a default test to repeat.

The downstream fixture measured a Direct total of 12,280,922,112 bytes; its two heap sizes sum to this total. This is not an additional pool on top of nominal physical RAM. Its queues report 64 timestamp bits and a 10 ns period; external accuracy and actual clock/utilization counters remain unproved.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [2026-09-16: what the allocator serves, and how AGC is reachable](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-16-what-the-allocator-serves-and-how-agc-is-reachable)
- [2026-09-16: the first compute dispatch, and what its packet shape needs](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-16-the-first-compute-dispatch-and-what-its-packet-shape-needs)
- [2026-09-16: the driver's vk_meta clear renders](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-16-the-drivers-vk_meta-clear-renders)
- [2026-09-17: the flip helper needs an open VideoOut, and mapped memory](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-17-the-flip-helper-needs-an-open-videoout-and-mapped-memory)
- [2026-09-17: the flip helper with a VideoOut open, from runner pid 109](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-17-the-flip-helper-with-a-videoout-open-from-runner-pid-109)
- [2026-09-17: what the reserved words hold, and how the driver makes them deterministic](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-17-what-the-reserved-words-hold-and-how-the-driver-makes-them-deterministic)
- [2026-09-17: the colour flush is not a wait (render to texture, C4)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-17-the-colour-flush-is-not-a-wait-render-to-texture-c4)
- [2026-09-17: depth through the driver (C5)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#2026-09-17-depth-through-the-driver-c5)
- [Mip levels: a linear texture's sample reads the descriptor's own address](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#mip-levels-a-linear-textures-sample-reads-the-descriptors-own-address)
- [An instance count is read by the draw immediately after it](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#an-instance-count-is-read-by-the-draw-immediately-after-it)
- [A driver frame is read back through the tiled layout, never row-major](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#a-driver-frame-is-read-back-through-the-tiled-layout-never-row-major)
- [A linear mip chain has no level selection: the descriptor is not what stops it](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/HARDWARE_FINDINGS.md#a-linear-mip-chain-has-no-level-selection-the-descriptor-is-not-what-stops-it)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="hardware-findings"></a>
<a id="2026-09-16-what-the-allocator-serves-and-how-agc-is-reachable"></a>
<a id="2026-09-16-the-first-compute-dispatch-and-what-its-packet-shape-needs"></a>
<a id="2026-09-16-the-drivers-vk_meta-clear-renders"></a>
<a id="2026-09-17-the-flip-helper-needs-an-open-videoout-and-mapped-memory"></a>
<a id="2026-09-17-the-flip-helper-with-a-videoout-open-from-runner-pid-109"></a>
<a id="2026-09-17-what-the-reserved-words-hold-and-how-the-driver-makes-them-deterministic"></a>
<a id="2026-09-17-the-colour-flush-is-not-a-wait-render-to-texture-c4"></a>
<a id="2026-09-17-depth-through-the-driver-c5"></a>
<a id="mip-levels-a-linear-textures-sample-reads-the-descriptors-own-address"></a>
<a id="an-instance-count-is-read-by-the-draw-immediately-after-it"></a>
<a id="a-driver-frame-is-read-back-through-the-tiled-layout-never-row-major"></a>
<a id="a-linear-mip-chain-has-no-level-selection-the-descriptor-is-not-what-stops-it"></a>
<a id="a-tiled-mip-chain-does-select-levels-and-its-layout-is-the-hardwares-own"></a>
<a id="the-tiled-mip-chain-layout-measured-to-the-byte"></a>
<a id="the-samplers-dst_sel-supplies-a-formats-missing-channels-not-its-format-field"></a>
<a id="a-tiled-row-keeps-four-texels-contiguous"></a>
<a id="an-srgb-fetch-linearises-the-first-three-fetched-components-not-the-channels"></a>
<a id="the-mip-chain-rule-checks-out-for-the-levels-that-are-not-in-the-tail"></a>
<a id="a-mip-tail-has-no-per-level-base-its-levels-are-interleaved-into-one-block"></a>
<a id="the-mip-tails-addressing-rule-checked-against-the-measured-bases"></a>
<a id="level-2s-base-is-0x8400-the-tail-rule-holds-for-all-three-tail-levels"></a>
<a id="a-tile-is-64-kib-of-elements-whatever-the-element-size"></a>
<a id="a-four-sample-colour-target-is-four-16-kib-sample-planes-turned-by-the-block"></a>
<a id="a-readable-gpu-clock-and-the-zpass_done-writes-wider-footprint"></a>
<a id="the-array-and-cube-layout-a-slice-is-a-chain-and-a-cube-is-six-slices"></a>
<a id="the-image-resource-descriptor-field-by-field-and-the-format-words"></a>
<a id="a-four-sample-depth-target-four-words-a-texel-and-what-the-write-needs"></a>
<a id="four-sample-depth-sixteen-byte-texels-and-a-clear-that-needs-no-map"></a>
<a id="the-unsigned-integer-fetches-work-with-the-unorm-selectors-the-signed-ones-do-not"></a>
<a id="a-wider-integer-texel-has-to-hold-a-value-a-byte-can-carry"></a>
<a id="what-the-signed-integer-fetch-did-channel-by-channel"></a>
<a id="the-signed-selectors-two-candidates-both-refuted"></a>
<a id="three-selector-candidates-and-what-they-say-to-fit-next"></a>
<a id="a-corrected-word-table-and-one-reading-that-has-to-be-thrown-away"></a>
<a id="the-signed-pairs-word-is-8_8_sint-19-and-the-earlier-refutations-were-reading-a-frame-that-could-not-pass"></a>
<a id="the-colour-targets-cb_color0_info-words-and-the-frames-that-hold-them"></a>
<a id="blending-through-the-driver-cb_blend0_control-the-fp16_abgr-export-and-what-the-three-families-hold"></a>
<a id="the-integer-and-half-float-colour-targets-and-the-compiler-crash-that-stops-the-signed-half"></a>
<a id="reason--abort-is-calledsystem"></a>
<a id="backtrace"></a>
<a id="acoregister_allocationacoprogram-acora_test_policy"></a>
<a id="acolower_to_hw_instracoprogram"></a>
<a id="acoanonymous-namespaceadd_entry"></a>
<a id="2026-09-18-a-title-loads-no-module-of-its-own-at-run-time"></a>
<a id="2026-09-19--fragment-inputs-alias-without-radvs-location-assignment"></a>
<a id="2026-09-19--the-tile-maps-are-addrlibs-sixteen-pipe-rows-and-a-two-byte-element-has-its-own"></a>
<a id="2026-09-19--the-three-format-items-on-the-console-a-two-byte-element-cannot-be-tiled-the-constant-factors-blend-exactly-and-a-four-sample-depth-image-copies"></a>
<a id="2026-09-19--the-transfer-rows-close-and-the-row-layouts-padding-is-part-of-the-proof"></a>
<a id="2026-09-19--a-vertex-attributes-absent-components-fetch-as-0-0-0-1-measured"></a>
<a id="2026-09-19-a-blit-destinations-bytes-are-the-formats-fetch-read-backwards"></a>
<a id="2026-09-19-the-sampler-words-the-last-fetch-rows-needed"></a>
<a id="2026-09-19-the-eight-byte-unsigned-fetch-and-a-compiler-that-compiles-once"></a>
<a id="2026-09-19-the-eight-byte-colour-map-is-addrlibs-row-and-the-console-agrees"></a>
<a id="2026-09-19-a-half-float-targets-words-and-the-pitch-a-sixteen-byte-target-still-wants"></a>
<a id="2026-09-19-a-two-channel-32-bit-target-wants-the-four-slot-export"></a>
<a id="2026-09-19-the-one-byte-elements-row-and-what-a-narrow-target-needs"></a>
<a id="2026-09-19-the-packed-16-bit-targets-and-the-blend-family-closed"></a>
<a id="2026-09-19-a-depth-image-in-a-shaders-descriptors-is-a-compiler-fault"></a>
<a id="2026-09-19-the-depth-words-a-d16-target-needs"></a>
<a id="2026-09-19-d16s-depth-attachment-and-how-the-console-rounds-a-depth-to-sixteen-bits"></a>
<a id="2026-09-20-a-sixteen-byte-colour-targets-pixel-stage-aborts-aco-as-a-processs-first-compile"></a>
<a id="2026-09-20-an-unsupported-image-is-refused-not-asserted----three-rounds-of-compiler-faults-were-one-assert"></a>
<a id="2026-09-20-the-sixteen-byte-colour-map-is-one-bug-and-it-sits-in-a-sixteen-row-band-of-the-last-tile-row"></a>
<a id="2026-09-20-the-sixteen-byte-tiles-twist-is-the-block-level-xor-four-sample-images-have"></a>
<a id="2026-09-20-the-twist-confirmed-and-applied----the-sixteen-byte-colour-rows-are-proved"></a>
<a id="2026-09-20-the-depth-pairs-sampler-and-blit-source-and-rung-10-closed"></a>
<a id="2026-09-20-the-compile-order-fault-reproduces-twice-and-differently-and-not-on-the-host"></a>
<a id="2026-09-20-the-audits-0-probe-reachable-was-a-tooling-artefact-and-the-clause-it-hid-is-real"></a>
<a id="2026-09-20-a-second-ps5-vulkan-implementation-corroborates-the-srgb-fetch-order-and-reads-the-depthstencil-clause-our-audit-used-to-miss"></a>
<a id="2026-09-20-the-stencil-plane-of-a-combined-depthstencil-attachment-measured"></a>
<a id="2026-09-20-the-byte-reversed-srgb-fetch-and-which-of-the-two-rows-the-curve-actually-blocks"></a>
<a id="2026-09-20-the-byte-reversed-srgb-colour-target-and-the-audits-last-row"></a>
<a id="2026-09-20-the-aco-divide-faults-mechanism-and-the-one-case-shape-that-reproduces-it"></a>
<a id="2026-09-20-the-packed-srgb-formats-storage-order-and-the-audits-last-row-closed"></a>
<a id="2026-09-20-the-sdk-fork-does-not-fix-the-compile-order-fault"></a>
<a id="2026-09-20-the-compile-order-sigfpe-was-the-runners-own-divisor-not-aco"></a>
<a id="depth-bias-the-two-enables-the-2-23-unit-and-an-inert-clamp-r1"></a>
<a id="2026-09-22-compute-reads-a-sampled-image-and-writes-a-storage-image"></a>
<a id="2026-09-22-single-level-padded-texture-pitch-r12"></a>
<a id="2026-09-22--r16-first-hardware-run-and-mip-tail-coverage-correction"></a>
<a id="2026-09-22--r16-corrected-mip-readback-accepted-pid-207"></a>
<a id="2026-09-23--r17-descriptor-arrays-accepted-pid-209"></a>
<a id="2026-09-23--r18-first-candidate-rejected-row-mip-origins-measured"></a>
<a id="2026-09-23--r18-row-mip-layout-accepted-pid-214"></a>
<a id="2026-09-23--r19-uint32-indexed-draws-accepted-pid-216"></a>
<a id="2026-09-23--r20-corrects-the-r10-readback-diagnosis-pid-219"></a>
<a id="2026-09-23-vkquake-target-cache-work-is-measurable-frame-cost"></a>
<a id="2026-09-23--r22-duplicate-target-flush-removal"></a>
<a id="2026-09-23--r23-swapchain-transfer-source-readback"></a>
<a id="2026-09-23--depth-state-persists-across-an-attachment-change"></a>
<a id="2026-09-23--sampler-lod-bias-readback-r26"></a>
<a id="2026-09-23--a-system-call-costs-20-us-colour-targets-need-no-blanket-flush"></a>
<a id="2026-09-24--a-bare-primitive-restart-write-lands-in-the-draw-before-it-r64"></a>
<a id="2026-09-24--every-submission-starts-with-primitive-restart-off-r65"></a>
<a id="2026-09-24--the-suspend-point-is-what-starts-a-submission-promptly-r68"></a>
<a id="2026-09-25--a-gpu-wait-in-a-user-stream-r70"></a>
<a id="2026-09-25--dual-source-blending-r71"></a>
<a id="2026-09-25--five-videoout-framebuffers-and-the-flip-helpers-buffer-field-r74"></a>
<a id="2026-09-25--sampling-a-four-sample-image-and-linear-colour-targets-r75-r77"></a>
<a id="2026-09-25--the-sample-locations-of-the-2x2-quad-and-two-and-eight-samples-r78"></a>
<a id="2026-09-25--sampler-lod-bias-to--16-r79"></a>
<a id="2026-09-26--videoouts-output-mode-selectors-r92"></a>
<a id="2026-09-26--an-agc-submissions-size-and-starting-state-radv-cts-1462"></a>
<a id="2026-09-26--e5b9g9r9-is-not-a-colour-target-radv-cts-1462"></a>
<a id="2026-09-26--agc-owns-the-tessellation-rings-registers-radv"></a>
<a id="2026-09-26--the-integer-dot-product-instructions-do-not-compute"></a>
<a id="2026-09-27--a-depth-only-htile-cleared-to-0-reads-back-1-radv"></a>
<a id="2026-09-27--a-shader-cannot-set-its-own-flat-scratch-base-radv"></a>
<a id="2026-09-27--per-vertex-fragment-inputs-arrive-rotated-radv"></a>
<a id="2026-09-27--the-depth-block-lays-out-d16-mips-like-gfx1013-radv"></a>
<a id="2026-09-27--threads-start-with-the-ieee-floating-point-state-platform"></a>
<a id="2026-09-27--a-compute-waves-tg_size-carries-no-gfx103-wave-id-radv"></a>
<a id="2026-09-27--the-ps5-compiler-target-assumes-flushed-denormals-toolchain"></a>
<a id="2026-09-27--the-rasterizer-has-no-variable-rate-shading-radv"></a>
<a id="2026-09-27--command-buffers-cannot-read-gpu-registers-back-radv"></a>
<a id="2026-09-27--a-legacy-geometry-shader-still-hangs-legacy-vs-and-tessellation-run-radv"></a>
<a id="2026-09-27--an-ngg-vertex-shaders-primitive-id-as-a-per-primitive-parameter-reads-0-radv"></a>
<a id="2026-09-27--a-title-can-load-the-ps4-gnm-driver-but-call-nothing-in-it"></a>
<a id="2026-09-27--acceleration-structures-build-right-radvs-traversal-assumed-top-half-addresses-radv"></a>
<a id="2026-09-27--the-gpus-fixed-function-blocks-are-gc-1013s-bc-250"></a>
<a id="2026-09-27--two-recorded-limitations-had-the-wrong-reason"></a>
<a id="2026-09-27--the-drivers-memory-is-cached-and-coherent-both-ways-anonymous-memory-takes-gpu-access-radv"></a>
<a id="2026-09-27--the-command-processor-rejects-dispatch_mesh_indirect_multi-radv"></a>
<a id="2026-09-27--videoout-flips-radvs-images-and-paces-fifo-presents-radv"></a>
<a id="2026-09-27--shader-compiles-are-5-6-times-slower-in-the-development-build-radv"></a>
<a id="2026-09-28--a-titles-file-system-slow-mode-changes-and-access-refused-platform"></a>
<a id="2026-10-04--videoout-scales-smaller-buffers-holds-three-sets-at-once-and-refuses-buffers-15-19-radv"></a>
<a id="2026-10-10--videoouts-120-hz-mode-follows-the-consoles-output-resolution-radv"></a>
<a id="2026-10-12--the-parameter-cache-rotates-a-primitives-vertices-to-the-leftmost-first-radv"></a>
