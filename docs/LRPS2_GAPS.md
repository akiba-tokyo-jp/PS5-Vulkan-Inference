# Inherited LRPS2 compatibility cases

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream LRPS2 work reduces application requirements to individual Vulkan format, sampler, memory, shader, and dynamic-state probes. It is graphics compatibility research, not this downstream's LLM or MOSS verification.

Use the exact failing requirement and its corrected readback/replay case. Do not infer a driver feature merely from application startup or hide named refusals by advertising unsupported limits.

When changing shared code, this collection can identify relevant graphics regressions. Running games or the old queues is not part of the current documentation scope.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Status (2026-09-25)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md#status-2026-09-25)
- [What the driver reported when I audited it](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md#what-the-driver-reported-when-i-audited-it)
- [The hardware renderer (GSDeviceVK), the shipping path](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md#the-hardware-renderer-gsdevicevk-the-shipping-path)
- [paraLLEl-GS, Profile 5's compute stress](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md#parallel-gs-profile-5s-compute-stress)
- [The rounds, in order](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/LRPS2_GAPS.md#the-rounds-in-order)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="lrps2-against-this-driver-the-gap-list-and-the-round-plan"></a>
<a id="status-2026-09-25"></a>
<a id="what-the-driver-reported-when-i-audited-it"></a>
<a id="the-hardware-renderer-gsdevicevk-the-shipping-path"></a>
<a id="hard-the-renderer-does-not-start-without-these"></a>
<a id="accuracy-and-performance-the-renderer-runs-without-these-less-well"></a>
<a id="parallel-gs-profile-5s-compute-stress"></a>
<a id="the-rounds-in-order"></a>
