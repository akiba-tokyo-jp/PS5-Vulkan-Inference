# Inherited geometry-shader compute lowering

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream RADV work investigates lowering geometry-stage behavior through compute where the console's fixed-function path differs from the compiler-compatible GPU profile. This is graphics emulation/lowering, not a matrix instruction unit.

Stage metadata, ordering, output buffers, shader ABI, and exact rendering checks are essential. A desktop RADV path or GFX label is not enough to enable unsupported native packets.

The completion experiment leaves NIR/ACO and geometry lowering unchanged. Consult the original reference only when a shared compiler or queue change reaches those paths.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Why](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#why)
- [How](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#how)
- [Build](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#build)
- [Shape in RADV](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#shape-in-radv)
- [Order of work](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#order-of-work)
- [Slice 1 (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#slice-1-2026-09-27)
- [Slice 2 (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#slice-2-2026-09-27)
- [Slice 3 (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#slice-3-2026-09-27)
- [Slice 4, pipeline libraries (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#slice-4-pipeline-libraries-2026-09-27)
- [Push constants in the rasterization copy (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#push-constants-in-the-rasterization-copy-2026-09-27)
- [Slice 5, tessellation (2026-09-27)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#slice-5-tessellation-2026-09-27)
- [Open](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RADV_GS_COMPUTE.md#open)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="geometry-shaders-the-hardware-cannot-run-radv-route-b"></a>
<a id="why"></a>
<a id="how"></a>
<a id="build"></a>
<a id="shape-in-radv"></a>
<a id="order-of-work"></a>
<a id="slice-1-2026-09-27"></a>
<a id="slice-2-2026-09-27"></a>
<a id="slice-3-2026-09-27"></a>
<a id="slice-4-pipeline-libraries-2026-09-27"></a>
<a id="push-constants-in-the-rasterization-copy-2026-09-27"></a>
<a id="slice-5-tessellation-2026-09-27"></a>
<a id="open"></a>
