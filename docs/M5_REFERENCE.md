# Inherited milestone-5 implementation reference

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_REFERENCE.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The original reference explains the compiler/runtime/graphics phases, version ladder, probe gating, and development loop. It is a map of upstream design and evidence, not this derivative's current work order.

Use native ABI, shader package, object-lifetime, command, limit, and format requirements as separate contracts. Capability advertisement must follow its own implementation and tests; code-path existence alone is insufficient.

For the downstream source pins and tested completion behavior, use the current specification and qualification report. Consult the original reference when a concrete inherited implementation mechanism is relevant.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Milestone 5 roadmap](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_REFERENCE.md#milestone-5-roadmap)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="milestone-5-reference"></a>
<a id="milestone-5-roadmap"></a>
<a id="handling-hardware-behaviour-not-yet-recorded"></a>
<a id="development-accelerator"></a>
<a id="phase-a-foundation-gate-shader-compilation-on-the-console"></a>
<a id="phase-b-first-end-to-end-vulkan-program-headless-triangle"></a>
<a id="phase-c-vulkan-tutorial-ladder-one-driver-step-per-chapter"></a>
<a id="workflow"></a>
<a id="steps"></a>
<a id="phase-d-breadth-and-benchmarks"></a>
<a id="phase-e-conformance-and-real-applications"></a>
<a id="vulkan-version-ladder"></a>
<a id="10-make-the-current-claim-true"></a>
<a id="11"></a>
<a id="12"></a>
<a id="13"></a>
<a id="14"></a>
<a id="version-track"></a>
<a id="version-driven-steps"></a>
<a id="implementation-probes"></a>
<a id="accelerator-details"></a>
