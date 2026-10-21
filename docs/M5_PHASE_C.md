# Milestone 5C: inherited graphics progression

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Phase C is the upstream chronological record of graphics probes, application-triggered regressions, candidate failures, fixes, and console acceptance. Letter/round identifiers can repeat across batches; cite a commit and case rather than a bare round number.

Preserve distinctions between host replay, measured GPU readback, visual application behavior, and deployment identity. Earlier unsupported/refused paths may have later fixes; the latest downstream result is not inferred by scanning an old refusal list.

The current fork's completion tests and MOSS/LLM gates are reported independently. This historical progression does not enqueue game tests or establish full CTS for the modified downstream artifacts.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [2026-09-15: C1 design](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-c1-design)
- [2026-09-15: Console run pid 134, the flip alone](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-console-run-pid-134-the-flip-alone)
- [2026-09-15: C1a, the driver's swapchain and presentation](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-c1a-the-drivers-swapchain-and-presentation)
- [2026-09-15: Console run pid 142, presenting through the driver](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-console-run-pid-142-presenting-through-the-driver)
- [2026-09-15: C1b design, colour clears on Mesa's vk_meta](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-c1b-design-colour-clears-on-mesas-vk_meta)
- [2026-09-15: Console run pid 117, the vk_meta clear](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-console-run-pid-117-the-vk_meta-clear)
- [2026-09-15: C1b driver work, in progress](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-15-c1b-driver-work-in-progress)
- [2026-09-16: Console run pid 107, the first compute dispatch](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-16-console-run-pid-107-the-first-compute-dispatch)
- [2026-09-16: Console run pid 107 again, the c0 golden file](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-16-console-run-pid-107-again-the-c0-golden-file)
- [2026-09-16: Console run pid 109, the driver clears through vk_meta](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-16-console-run-pid-109-the-driver-clears-through-vk_meta)
- [2026-09-17: Console run pid 110, the first capture carrying pipelines](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-17-console-run-pid-110-the-first-capture-carrying-pipelines)
- [2026-09-17: Console run pid 112, the driver's own submissions](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_C.md#2026-09-17-console-run-pid-112-the-drivers-own-submissions)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="milestone-5-phase-c-the-vulkan-tutorial-ladder"></a>
<a id="2026-09-15-c1-design"></a>
<a id="what-exists"></a>
<a id="decisions"></a>
<a id="runner-probe-c1-present-set-m3"></a>
<a id="pc-verification"></a>
<a id="2026-09-15-console-run-pid-134-the-flip-alone"></a>
<a id="findings"></a>
<a id="golden-files-and-pc-checks"></a>
<a id="next"></a>
<a id="2026-09-15-c1a-the-drivers-swapchain-and-presentation"></a>
<a id="driver"></a>
<a id="tests-and-tools"></a>
<a id="pc-results"></a>
<a id="validation-layer"></a>
<a id="2026-09-15-console-run-pid-142-presenting-through-the-driver"></a>
<a id="findings-1"></a>
<a id="open-for-c1"></a>
<a id="2026-09-15-c1b-design-colour-clears-on-mesas-vk_meta"></a>
<a id="what-vk_meta-asks-of-the-driver"></a>
<a id="question-1-how-push-constants-reach-the-shader"></a>
<a id="question-2-the-vk_meta_device_init-flags"></a>
<a id="question-3-vkcmdpushconstants"></a>
<a id="question-4-what-the-clear-draw-emits"></a>
<a id="the-probe-this-needs"></a>
<a id="2026-09-15-console-run-pid-117-the-vk_meta-clear"></a>
<a id="findings-2"></a>
<a id="golden-files-and-pc-checks-1"></a>
<a id="2026-09-15-c1b-driver-work-in-progress"></a>
<a id="done"></a>
<a id="left-to-do"></a>
<a id="2026-09-16-console-run-pid-107-the-first-compute-dispatch"></a>
<a id="the-dispatch"></a>
<a id="checks"></a>
<a id="open"></a>
<a id="2026-09-16-console-run-pid-107-again-the-c0-golden-file"></a>
<a id="what-the-capture-needed"></a>
<a id="the-golden-file-and-the-pc-checks"></a>
<a id="2026-09-16-console-run-pid-109-the-driver-clears-through-vk_meta"></a>
<a id="what-this-closes-and-what-it-does-not"></a>
<a id="2026-09-17-console-run-pid-110-the-first-capture-carrying-pipelines"></a>
<a id="step-2s-premise-was-wrong-a-raw-agc-reference-cannot-pin-two-pipelines"></a>
<a id="2026-09-17-console-run-pid-112-the-drivers-own-submissions"></a>
<a id="2026-09-17-console-run-pid-113-the-videoout-handle-and-what-a-flip-holds"></a>
<a id="the-flips-say-something-about-the-flip-helper"></a>
<a id="what-the-comparison-does-with-it"></a>
<a id="2026-09-17-console-runs-pid-117-and-115-the-flip-helper-out-of-context"></a>
<a id="2026-09-17-console-run-pid-109-the-flip-helper-with-the-drivers-videoout-open"></a>
<a id="2026-09-17-console-run-pid-110-and-c1bs-pc-side-closes"></a>
<a id="what-had-to-change"></a>
<a id="the-comparison"></a>
<a id="2026-09-17-the-proxy-comparison-is-gone"></a>
<a id="2026-09-17-the-probe-spir-v-moves-to-vulkan-10-and-c1s-last-finding-closes"></a>
<a id="2026-09-17-console-runs-pid-119-120-and-121----c2s-indexed-draw-and-the-three-things-that-had-to-be-true-first"></a>
<a id="2026-09-17-console-run-pid-122----c2s-staging-upload-and-buffers-copied-at-a-submissions-split-point"></a>
<a id="2026-09-17-c2-closes----the-tutorials-vertex-and-index-programs-and-copies-at-submission-split-points"></a>
<a id="2026-09-17-console-run-pid-123----c3s-uniform-buffer-from-an-application-descriptor-set"></a>
<a id="2026-09-17-console-run-pid-124----c3s-transformed-quad-and-c3-closes"></a>
<a id="2026-09-17-console-run-pid-126----c4s-texture-sampled-through-the-driver"></a>
<a id="2026-09-17-c4s-render-to-texture-on-the-console-runs-pid-143-148"></a>
<a id="2026-09-17-c5s-depth-work-and-what-two-console-runs-say-pids-149-150"></a>
<a id="2026-09-17-c5s-depth-test-and-write-work-the-clear-does-not-pids-151-153"></a>
<a id="2026-09-17-c5-closes----depth-through-the-driver-proven-on-the-console"></a>
<a id="2026-09-17-v0-formats----the-reported-tables-audited-and-observed-pid-161"></a>
<a id="2026-09-17-v0-query-and-a-console-that-runs-batteries-by-itself-pids-162-111"></a>
<a id="2026-09-17-v0-query-closes----the-drivers-own-occlusion-queries-pids-113-115"></a>
<a id="2026-09-17-c7s-mip-probe-and-what-the-console-does-with-a-mip-chain-pids-117-134"></a>
<a id="2026-09-17-c2s-base-vertex-and-instancing-still-open-pids-141-143"></a>
<a id="2026-09-17-c2-closes-for-real----instancing-and-two-defects-it-found"></a>
<a id="2026-09-17-c7s-mip-sampling-bisected-to-the-descriptor-and-past-it"></a>
<a id="2026-09-17-c7s-tiled-chain-selects-levels----the-layout-is-what-is-wrong"></a>
<a id="2026-09-17-c7s-mip-sampling-works----the-tiled-chain-reads-all-five-levels"></a>
<a id="2026-09-17-v0-robust----10s-one-required-feature-is-on"></a>
<a id="2026-09-17-d1s-dynamic-uniform-buffer"></a>
<a id="2026-09-17-v0-formats-sampled-families-seventeen-required-formats"></a>
<a id="2026-09-17-c7s-image-copies-and-the-one-to-one-blit"></a>
<a id="2026-09-17-c7s-scaled-blit"></a>
<a id="2026-09-17-c7s-per-format-blits-blit_src-for-every-sampled-format"></a>
<a id="2026-09-17-c8s-four-sample-target"></a>
<a id="2026-09-17-c8s-sample-positions-cannot-come-from-the-shader"></a>
<a id="2026-09-18-level-2s-base-is-0x8400-and-addrlib-is-the-layouts-oracle"></a>
<a id="2026-09-18-a-view-whose-component-mapping-is-not-the-identity-is-refused"></a>
<a id="2026-09-18-c2s-two-transfer-commands-implemented-and-read-back"></a>
<a id="2026-09-18-the-image-readback-implemented-and-compared-byte-for-byte"></a>
<a id="2026-09-18-the-colour-clear-implemented-and-read-back"></a>
<a id="2026-09-18-the-indirect-draws-read-on-the-cpu-and-compared-with-the-consoles-frame"></a>
<a id="2026-09-18-c8s-four-sample-map-and-the-resolve-measured-on-the-console"></a>
<a id="2026-09-18-d2-compute-behind-the-vulkan-api"></a>
<a id="2026-09-18-d2s-indirect-dispatch"></a>
<a id="2026-09-18-vkcmdcopyquerypoolresults"></a>
<a id="2026-09-18-vkcmdcleardepthstencilimage"></a>
<a id="2026-09-18-the-consoles-gpu-clock-recorded-v0-querys-timestamp-probe"></a>
<a id="2026-09-18-vkcmdwritetimestamp-the-clock-behind-the-vulkan-api"></a>
<a id="2026-09-18-v0-formats-integer-vertex-positions-two-rows-closed"></a>
<a id="2026-09-18-c7s-tiled-upload-the-driver-fills-a-mip-chain-itself"></a>
<a id="2026-09-18-vkcreatebufferview-the-last-command-with-no-path"></a>
<a id="2026-09-18-d1s-texture-arrays-confirmed-on-the-console"></a>
<a id="2026-09-18-d1s-cubemaps-confirmed-on-the-console-arrays-and-cubes-done"></a>
<a id="c8s-four-sample-depth-clear-and-the-layout-behind-it"></a>
<a id="v0-formats-the-packed-families-fetch"></a>
<a id="v0-formats-the-packed-families-blit-source"></a>
<a id="v0-formats-the-unsigned-integer-families-fetch"></a>
<a id="v0-formats-the-wider-unsigned-integer-families"></a>
<a id="v0-formats-the-ten-bit-unsigned-format"></a>
<a id="v0-formats-the-signed-integer-families-and-the-pairs-word"></a>
<a id="v0-formats-the-four-byte-colour-targets"></a>
<a id="v0-formats-the-colour-targets-blending"></a>
<a id="v0-formats-the-integer-and-half-float-colour-targets"></a>
<a id="2026-09-19--retroarch-multi-input-fragment-shader-correction"></a>
<a id="2026-09-19--the-three-format-items-on-the-console-pid-244-jobsformat-items"></a>
<a id="2026-09-19--rung-round-1-the-25-transfer_src-rows-pid-266-jobsv0-transfer-formats"></a>
<a id="2026-09-19--rung-round-2-the-vertex-rows-are-the-enums-not-the-probers-offline"></a>
<a id="2026-09-19--rung-round-3-the-vertex-case-is-built-the-console-was-busy-offline"></a>
<a id="2026-09-19--rung-round-3-finished-the-nine-vertex-rows-pid-283-jobsv0-vertex-formats"></a>
<a id="2026-09-19--rung-round-4-the-blit-sources-pid-160-jobsc7-blit"></a>
<a id="2026-09-19--rung-round-5-the-blit-destinations-pid-290-jobsc7-blit-dst"></a>
<a id="2026-09-19--rung-round-6-the-fetch-rows-pid-296-jobsv0-snorm"></a>
<a id="2026-09-19--rung-round-7-the-eight-byte-unsigned-row-pids-320-and-327-jobsv0-u16-and-jobsv0-u16-blit"></a>
<a id="2026-09-19--rung-round-8-the-eight-byte-colour-target-pid-337-jobsv0-wide-target"></a>
<a id="2026-09-19--rung-round-9-the-wide-float-target-pid-109-jobsv0-wide2"></a>
<a id="2026-09-19--rung-round-10-the-two-channel-32-bit-targets-pid-112-jobsv0-wide3"></a>
<a id="2026-09-19--rung-round-11-the-narrow-targets-pid-117-jobsv0-narrow"></a>
<a id="2026-09-19--rung-round-12-the-packed-16-bit-targets-pid-118-jobsv0-packed"></a>
<a id="2026-09-19--rung-round-13-the-depth-rows-are-the-compilers-not-the-hardwares-pids-119-121-jobsv0-depth"></a>
<a id="2026-09-19--rung-round-14-the-d16-depth-attachments-groundwork-pid-125-jobsv0-depth2"></a>
<a id="2026-09-19--rung-round-15-the-d16-depth-attachment-pid-129-jobsv0-d16"></a>
<a id="2026-09-20--rung-round-16-the-sixteen-byte-rows-first-compile-and-the-ten-signed-probes-pids-133-135-139-jobsv0-wide16"></a>
<a id="2026-09-20--rung-round-17-the-compiler-faults-were-one-assert-in-vkcreateimage-rounds-4-13-and-16-re-read"></a>
<a id="2026-09-20--rung-round-18-nine-signed-colour-attachments-proved-and-the-sixteen-byte-maps-one-band-pids-110-111-jobsv0-sint-jobsv0-wide16"></a>
<a id="2026-09-20--rung-round-19-the-sixteen-byte-maps-twist-measured-by-a-ramp-frame-pids-113-115-jobsv0-wide16-ramp"></a>
<a id="2026-09-20--rung-round-20-the-sixteen-byte-twist-applied-three-more-rows-proved-pids-116-118-jobsv0-wide16-ramp-jobsv0-wide16-jobsv0-sint"></a>
<a id="2026-09-20--rung-round-21-the-depth-pair-proved-and-rung-10-closed-pids-126-128-jobsv0-depth-pair-jobsv0-transfer-formats"></a>
<a id="2026-09-20--blocker-round-1-the-eight-bit-vertex-formats-pid-110-jobsv0-vertex-formats"></a>
<a id="2026-09-20--blocker-round-2-the-sixteen-bit-vertex-formats-pid-111-jobsv0-vertex-formats-16"></a>
<a id="2026-09-20--blocker-round-3-the-8888-snorm-sint-and-uint-layouts-and-the-vertex-enum-closed-pid-112-jobsv0-vertex-formats-8888"></a>
<a id="2026-09-20--blocker-round-4-groundwork-the-texel-buffer-descriptor-mechanism-no-claims"></a>
<a id="blocker-round-5-the-uniform-texel-buffer-proved-pid-130"></a>
<a id="blocker-round-6-the-storage-texel-buffer-proved-pid-135"></a>
<a id="blocker-round-7-groundwork-the-sdk-tree-adapter-030-without-moving-the-compiler"></a>
<a id="blocker-round-7-groundwork-the-storage-images-descriptor-path-no-claims"></a>
<a id="blocker-round-7-the-storage-image-proved-pid-161"></a>
<a id="blocker-round-8-aco-stability----the-three-shapes-re-measured"></a>
<a id="blocker-round-9-the-storage-image-atomics-proved----the-descriptor-blocker-closed"></a>
<a id="2026-09-20---blocker-round-11-the-audits-conditional-cells-and-the-clause-they-hid"></a>
<a id="2026-09-20---blocker-round-12-groundwork-the-stencil-paths-machinery-no-claims"></a>
<a id="2026-09-20---blocker-round-12-the-claim-the-stencil-path-proved"></a>
<a id="2026-09-20---blocker-round-13-the-byte-reversed-srgb-fetch-and-the-row-the-curve-does-not-block"></a>
<a id="2026-09-20---blocker-round-14-the-byte-reversed-srgb-target----the-audits-list-is-one-row"></a>
<a id="2026-09-20---blocker-round-15-the-aco-faults-mechanism-from-one-case-and-a-missing-guard"></a>
<a id="2026-09-20---blocker-round-16-the-sdk-fork-migrations-work-list-verified"></a>
<a id="2026-09-20---blocker-round-17-the-packed-srgb-row-and-a-format-audit-with-no-gaps"></a>
<a id="2026-09-20-the-compiler-migration-to-the-sdks-030-fork"></a>
<a id="2026-09-20--the-aco-rounds-fault-was-the-runners-zero-divisor-and-the-migrations-goldens-are-re-captured"></a>
<a id="2026-09-20--r2-the-samplers-address-modes-and-the-default-one"></a>
<a id="2026-09-20--r1-culling-and-rasterizer-discard-and-depth-bias-left-named"></a>
<a id="2026-09-20--r3-the-stencil-clears-value-and-the-workaround-that-names-its-own-retirement"></a>
<a id="2026-09-20--r5-and-r4-the-resolve-refusals-sentence-and-what-the-audits-cannot-see"></a>
<a id="2026-09-20--the-stale-runtime-the-r-round-ran-against-the-one-stream-it-moved-and-the-waves-guards-remaining-route"></a>
<a id="2026-09-20--r1s-depth-bias-the-two-enables-the-unit-the-console-measured-and-the-clamp-the-hardware-does-not-do"></a>
<a id="2026-09-20--r5s-refusal-proved-with-the-requests-own-probe"></a>
<a id="2026-09-20--r8-and-the-clamp-decision-the-depth-bias-through-vk_dynamic_state_depth_bias"></a>
<a id="2026-09-20--r9-push-constants-do-not-reach-a-shader-from-an-applications-spir-v"></a>
<a id="2026-09-20--r7-the-two-set-refusal-is-confirmed-and-the-route-this-driver-favours"></a>
<a id="2026-09-20--r4s-coverage-note-corrected-the-runner-does-install-a-messenger"></a>
<a id="2026-09-20--r9-fixed-the-compiler-declared-no-push-constant-argument-and-now-it-does"></a>
<a id="2026-09-20--r4s-residual-gap-the-colour-clear-read-back-with-nothing-over-it"></a>
<a id="2026-09-21--r7-round-1-one-descriptor-set-layout-per-set-and-the-push-constant-package-that-was-stale"></a>
<a id="2026-09-21--the-probe-packages-get-a-gate-because-the-consoles-compile-check-does-not-cover-them"></a>
<a id="2026-09-21--phase-e1-opens-the-devices-reporting-becomes-an-artefact-not-a-claim"></a>
<a id="2026-09-21--the-inventory-gains-the-format-matrix-and-it-already-disagrees-with-itself"></a>
<a id="2026-09-21--the-cts-pin-is-a-fetch-and-its-record-separates-declared-from-compiled"></a>
<a id="2026-09-21--the-ctss-external-dependencies-are-fetched-and-all-seven-match-the-pins"></a>
<a id="2026-09-21--the-cts-runs-against-this-driver-and-its-first-five-failures-are-all-reporting"></a>
<a id="2026-09-21--round-6-the-first-cts-failure-a-version-the-driver-was-claiming-but-not-honouring"></a>
<a id="2026-09-21--round-7-the-r32_sfloat-colour-target-required-by-the-cts-and-proved-on-the-console"></a>
<a id="2026-09-21--round-8-r32_sfloats-texel-buffer-bits-proved-and-one-bit-left-unclaimed"></a>
<a id="2026-09-21--round-9-r32_sfloats-vertex-bit-and-the-cts-case-closes"></a>
<a id="2026-09-21--round-10-the-formatting-policy-stops-being-a-habit"></a>
<a id="2026-09-21--round-11-the-atomic-bit-earned-by-a-probe-that-says-what-a-store-cannot"></a>
<a id="2026-09-21--round-12-the-version-case-is-a-harness-finding-with-four-candidates-eliminated"></a>
<a id="2026-09-21--round-13-the-compressed-tile-is-asked-of-addrlib-not-guessed"></a>
<a id="2026-09-21--r7-round-2-one-table-per-set-one-pointer-per-set-and-the-debug-api-that-says-so"></a>
<a id="2026-09-21--r7-round-3-vkquakes-shape-read-out-of-both-sets"></a>
<a id="2026-09-21--r7-round-4-the-fallout-and-the-stream-the-two-sides-agree-on-word-for-word"></a>
<a id="2026-09-21--the-anisotropy-gate-a-flag-that-cannot-ask-for-anything-proved-by-an-identity"></a>
<a id="2026-09-21--a-coverage-line-that-claimed-a-mirrored-blit-no-evidence-contains"></a>
<a id="2026-09-21--step-0-the-mboit-input-attachments-are-behind-a-macro-and-conditional"></a>
<a id="2026-09-21--r7-step-1b-the-loop-the-probe-and-the-second-attachment-that-does-not-land"></a>
<a id="2026-09-21--r7-step-1b-the-write-masks-were-the-cause-and-my-base_ext-diagnosis-was-wrong"></a>
<a id="2026-09-21--the-count-of-four-stops-earlier-than-the-mask-measured-on-the-host"></a>
<a id="2026-09-22--r3-vkcreatebufferview-resolved-every-range-but-the-sentinel"></a>
<a id="2026-09-22--r5-an-attachment-format-is-one-an-input-attachment-may-name"></a>
<a id="2026-09-22--r2-the-separated-sampler-and-image-are-one-mechanism-and-the-identity-holds"></a>
<a id="2026-09-22-r7-promoted-to-startup--compute-descriptor-tables"></a>
<a id="2026-09-22--r6s-mapping-lands-its-case-is-parked-on-a-wedge-and-a-fragment-less-draft-is-inherited"></a>
<a id="2026-09-22--the-strip-wedge-was-the-harness-aborting-and-r6-linked-the-strip-as-a-fan"></a>
<a id="2026-09-22--r8-the-line-list-mapped-through-the-compiler-the-link-and-three-draw-words"></a>
<a id="2026-09-22--the-fragment-less-pipeline-gets-its-probe-and-its-host-gate"></a>
<a id="2026-09-22--r4-the-swapchain-refuses-what-the-surface-does-not-allow-by-field"></a>
<a id="2026-09-22--r9-specialization-constants-proved-by-four-frames-and-two-refusals"></a>
<a id="2026-09-22--r10-second-ask-a-shader-the-compiler-cannot-lower-is-refused-not-fatal"></a>
<a id="2026-09-22--r10-first-ask-the-subpass-read-through-its-descriptor"></a>
<a id="r10s-subpass-read-measured-on-the-console-the-mechanism-works-the-x-scale-does-not"></a>
<a id="2026-09-22--correction-the-system-loader-owns-the-surface-create-boundary"></a>
<a id="2026-09-22--r11-deferred-secondaries-remove-the-first-recording-refusal"></a>
<a id="2026-09-22--r11-port-response-named-padded-row-refusal"></a>
<a id="2026-09-22--correction-stale-archive-invalidated-the-r12-host-claim"></a>
<a id="2026-09-22--r12-resumed-padded-32-wide-texture-readback-passes"></a>
<a id="2026-09-22--r12-port-acceptance-first-visible-frame-then-r13-staging-memory"></a>
<a id="2026-09-22--r13-bounded-row-upload-metadata-host-and-ps5-proof"></a>
<a id="2026-09-22--r13-port-result-and-user-cache-priority"></a>
<a id="2026-09-22--persistent-shader-cache-host-checks-and-ps5-coldwarm-acceptance"></a>
<a id="2026-09-22--r14-single-draw-stride-accepted"></a>
<a id="2026-09-22--r15-independent-dynamic-ubo-offsets-accepted"></a>
<a id="correction-earlier-d1-test-wrote-a-mismatched-descriptor-type"></a>
<a id="2026-09-22--r16-first-hardware-run-and-mip-tail-coverage-correction"></a>
<a id="2026-09-22--r16-corrected-candidate-parked-after-contradictory-readback"></a>
<a id="2026-09-22--r16-corrected-mip-readback-accepted-pid-207"></a>
<a id="2026-09-22--r16-vkquake-consumption-pid-208"></a>
<a id="2026-09-23--r17-descriptor-arrays-accepted-pid-209"></a>
<a id="2026-09-23--r18-image-shape-identified-vkquake-pid-210"></a>
<a id="2026-09-23--r18-rejected-candidate-pid-211"></a>
<a id="2026-09-23--r18-row-mip-layout-accepted-pid-214"></a>
<a id="2026-09-23--vkquake-consumes-r18-r19-is-32-bit-indices"></a>
<a id="2026-09-23--r19-uint32-indexed-draws-accepted-pid-216"></a>
<a id="2026-09-23--r20-corrects-the-r10-readback-diagnosis-pid-219"></a>
<a id="2026-09-23-r21-opt-in-queue-timings-for-vkquake"></a>
<a id="2026-09-23--r22-duplicate-target-flush-removal"></a>
<a id="2026-09-23--r23-swapchain-transfer-source-readback"></a>
<a id="2026-09-23--r25-depth-state-after-detaching-the-attachment"></a>
<a id="2026-09-23--r26-sampler-bias-for-vkquake-scaling"></a>
<a id="2026-09-23--r27-pipeline-blend-control-restored"></a>
<a id="2026-09-23--r28-cpu-copy-timing-isolates-the-slow-map-class"></a>
<a id="2026-09-23--r29-common-tile-address-evaluation"></a>
<a id="2026-09-23--internal-nir-cache-candidate-parked-for-console-acceptance"></a>
<a id="2026-09-23--vkquake-owner-confirmation-and-readme-refresh"></a>
<a id="2026-09-24--per-draw-state-gpu-transfers-device-local-memory-and-a-fifo-swapchain"></a>
<a id="2026-09-24--dolphin-bring-up-r57-r64"></a>
<a id="2026-09-24--r65-every-submission-starts-with-primitive-restart-off"></a>
<a id="2026-09-24--r66-uniform-buffers-bound-their-loads"></a>
<a id="2026-09-24--r67-the-profile-stamps-each-submission-with-the-gpu-clock"></a>
<a id="2026-09-24--r68-submission-modes-cycled-under-the-profile"></a>
<a id="2026-09-24--r69-the-queue-does-not-wait-for-a-submissions-last-step"></a>
<a id="2026-09-25--r70-gpu-barriers-instead-of-submission-splits"></a>
<a id="2026-09-25--r71-dual-source-blending"></a>
<a id="2026-09-25--r72-texel-buffers-of-the-32-bit-record-count"></a>
<a id="2026-09-25--r73-target-defaults-read-once"></a>
<a id="2026-09-25--r74-a-swapchain-has-the-images-it-asks-for-up-to-five"></a>
<a id="2026-09-25--r75-a-four-sample-image-is-sampled"></a>
<a id="2026-09-25--r76-vkcmdresolveimage-on-the-gpu"></a>
<a id="2026-09-25--r77-colour-targets-stored-in-rows"></a>
<a id="2026-09-25--r78-two-and-eight-samples-every-pixels-sample-locations"></a>
<a id="2026-09-25--a-zeroed-mapping-is-neither-released-nor-counted"></a>
<a id="2026-09-25--the-profile-names-what-holds-direct-memory"></a>
<a id="2026-09-25--r79-sampler-lod-bias-to--16"></a>
<a id="2026-09-25--r80-the-shader-cache-writes-its-files-on-a-thread-of-its-own"></a>
<a id="2026-09-25--the-runner-cases-gate-is-green-again"></a>
<a id="2026-09-25--r81-r84-what-lrps2s-hardware-renderer-needs-to-start"></a>
<a id="2026-09-25--r85-the-line-width-as-dynamic-state"></a>
<a id="2026-09-25--r86-gpu-visible-memory-outside-the-address-window"></a>
<a id="2026-09-25--r87-the-gpu-memory-ceiling"></a>
<a id="2026-09-26--r88-vkdevicememory-outside-the-window-a-12-gib-heap"></a>
<a id="2026-09-26--r89-a-non-indexed-draws-first-vertex-and-a-first-instance"></a>
<a id="2026-09-26--r90-image-clears-on-the-gpu-and-a-step-end-that-flushes-every-cache"></a>
<a id="2026-09-26--r91-the-tiled-colour-maps-read-off-the-gpus-own-storage"></a>
<a id="2026-09-26--r92-the-output-modes-videoout-takes"></a>
<a id="2026-09-26--r93-the-devices-tracked-lists-under-a-lock-a-120-hz-output-checked"></a>
<a id="2026-09-26--r94-pipelines-compile-on-several-threads-at-once"></a>
<a id="2026-09-26--r95-uploads-into-tiled-images-a-run-at-a-time"></a>
