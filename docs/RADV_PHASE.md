# Inherited PS5 RADV port history

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream phase record documents its Mesa PS5 winsys, native runtime fixes, Vulkan feature progression, cache/queue work, and CTS/application runs. Attribute those results to their original authors and revisions.

The downstream qualification pins Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0 and changes only one winsys member. It does not import every later upstream change or claim all earlier upstream tests were rerun on the modified archive.

Use the current qualification report for this derivative's exact archive/SELF identities, failed LLM quality gate, latency limits, and restored MOSS state. Review upstream history before proposing a feature already implemented there.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [2026-09-26 — the CTS runs on the console](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-26--the-cts-runs-on-the-console)
- [2026-09-26 — tessellation and geometry](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-26--tessellation-and-geometry)
- [2026-09-27 — shader objects, host image copy, depth clears](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--shader-objects-host-image-copy-depth-clears)
- [2026-09-27 — graphicsfuzz, device-generated commands, scratch](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--graphicsfuzz-device-generated-commands-scratch)
- [2026-09-27 — no variable-rate shading](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--no-variable-rate-shading)
- [2026-09-27 — capture and replay, shader objects, transform feedback](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--capture-and-replay-shader-objects-transform-feedback)
- [2026-09-27 — pipeline executable properties, memory streams](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--pipeline-executable-properties-memory-streams)
- [2026-09-27 — link bindings, the implicit primitive ID](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--link-bindings-the-implicit-primitive-id)
- [2026-09-27 — geometry shaders as compute: transform feedback works](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--geometry-shaders-as-compute-transform-feedback-works)
- [2026-09-27 — ray queries work; the chip description audited against GFX1013](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--ray-queries-work-the-chip-description-audited-against-gfx1013)
- [2026-09-27 — main-1 ends; conditional capture from a geometry shader](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--main-1-ends-conditional-capture-from-a-geometry-shader)
- [2026-09-27 — the GFX1013 traits gate; four branches in ps5-port](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_PHASE.md#2026-09-27--the-gfx1013-traits-gate-four-branches-in-ps5-port)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="radv-on-the-console-run-log"></a>
<a id="2026-09-26--the-cts-runs-on-the-console"></a>
<a id="2026-09-26--tessellation-and-geometry"></a>
<a id="2026-09-27--shader-objects-host-image-copy-depth-clears"></a>
<a id="2026-09-27--graphicsfuzz-device-generated-commands-scratch"></a>
<a id="2026-09-27--no-variable-rate-shading"></a>
<a id="2026-09-27--capture-and-replay-shader-objects-transform-feedback"></a>
<a id="2026-09-27--pipeline-executable-properties-memory-streams"></a>
<a id="2026-09-27--link-bindings-the-implicit-primitive-id"></a>
<a id="2026-09-27--geometry-shaders-as-compute-transform-feedback-works"></a>
<a id="2026-09-27--ray-queries-work-the-chip-description-audited-against-gfx1013"></a>
<a id="2026-09-27--main-1-ends-conditional-capture-from-a-geometry-shader"></a>
<a id="2026-09-27--the-gfx1013-traits-gate-four-branches-in-ps5-port"></a>
<a id="2026-09-27--ray-tracing-pipelines-capture-and-replay-sparse-calibrated-timestamps"></a>
<a id="2026-09-27--merged-1-triage-sparse-descriptor-buffers-the-sparse-queue-a-cts-test-bug"></a>
<a id="2026-09-27--queues-memory-types-and-slice-5-merged-mesh-shaders-a-videoout-swapchain"></a>
<a id="2026-09-27--vkquake-runs-on-radv"></a>
<a id="2026-09-28--vkquake-ships-on-radv"></a>
<a id="2026-09-28--mesh-workgroups-run-once-mesh-shaders-not-reported-yet"></a>
<a id="2026-09-28--task-shaders-on-the-graphics-ring"></a>
<a id="2026-09-28--ray-tracing-group-handles-captured-and-replayed"></a>
<a id="2026-09-28--radvs-shader-cache-on-the-console"></a>
<a id="2026-09-28--retroarch-runs-on-radv"></a>
<a id="2026-09-28--retroarchs-release-battery-passes-on-radv"></a>
<a id="2026-09-28--compile-time-on-the-console-the-heaps-lock"></a>
<a id="2026-09-28--the-shader-caches-reads-an-exclusive-mode"></a>
<a id="2026-09-28--the-second-full-cts-run-the-fork-on-main"></a>
<a id="2026-09-28--full-1-interrupted-once-by-me"></a>
<a id="2026-09-29--full-1-complete-no-failure"></a>
<a id="2026-09-30--threaded-recordings-gate-threaded-1"></a>
<a id="2026-10-04--a-display-mode-for-each-size-videoout-takes-ps5-mesa-7b59ef2"></a>
<a id="2026-10-10--11988-hz-counts-only-when-offered-and-taken-ps5-mesa-47e9eb6"></a>
<a id="2026-10-12--fragment-shader-barycentrics-in-order"></a>
