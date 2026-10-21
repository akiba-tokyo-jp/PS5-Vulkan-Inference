# Barycentric features and the PS5 compatibility profile

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BARYCENTRIC_GFX101.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream work investigates shader interpolation/barycentric requirements against the console's mixed fixed-function and shader compatibility model. A PC GPU name is not evidence that every PC instruction or feature is present.

Separate Vulkan feature advertisement, compiler lowering, native metadata, and actual pixel readback. Preserve fallback/refusal behavior when required hardware or a validated emulation path is unavailable.

This graphics research is not an AI matrix-acceleration result. It remains relevant when changing shared ACO/NIR capability handling or importing desktop AMD assumptions.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [What the hardware does](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BARYCENTRIC_GFX101.md#what-the-hardware-does)
- [What the driver does](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BARYCENTRIC_GFX101.md#what-the-driver-does)
- [What it does not do](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BARYCENTRIC_GFX101.md#what-it-does-not-do)
- [Evidence](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BARYCENTRIC_GFX101.md#evidence)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="fragment-shader-barycentrics-on-the-ps5s-parameter-cache"></a>
<a id="what-the-hardware-does"></a>
<a id="what-the-driver-does"></a>
<a id="what-it-does-not-do"></a>
<a id="evidence"></a>
