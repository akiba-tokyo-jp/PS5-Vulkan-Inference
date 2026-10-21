# Inherited Vulkan format audit

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream audit distinguishes required formats, reported features, image-format combinations, and tested resource/attachment paths. A format constant or copy implementation is not proof of sampling, rendering, blending, or every aspect/sample count.

Keep row/tiled layouts, element sizes, mip storage, depth/stencil planes, and attachment/export constraints explicit. Refusals need targeted evidence before advertisement changes; desktop AddrLib assumptions require console readback.

The inference completion experiment does not change format exposure or qualify this entire audit again. Use actual queried capabilities and the original source record for graphics integration.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [What the audit says today](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#what-the-audit-says-today)
- [The gaps, and why each one is one](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#the-gaps-and-why-each-one-is-one)
- [The audit's list, row by row](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#the-audits-list-row-by-row)
- [What is parked, and on what](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#what-is-parked-and-on-what)
- [The reference inputs these closures use](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#the-reference-inputs-these-closures-use)
- [What this step does not claim](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/V0_FORMATS_AUDIT.md#what-this-step-does-not-claim)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="v0-formats-the-required-format-tables"></a>
<a id="what-the-audit-says-today"></a>
<a id="the-gaps-and-why-each-one-is-one"></a>
<a id="the-audits-list-row-by-row"></a>
<a id="what-is-parked-and-on-what"></a>
<a id="the-reference-inputs-these-closures-use"></a>
<a id="what-this-step-does-not-claim"></a>
