# Native AGC entry-point reference

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream probe separates module availability, symbol lookup, ABI declarations, and successful GPU behavior. Resolving a function does not prove its argument contract or a Vulkan feature.

Use public OSS declarations and the pinned SDK. Preserve calling conventions, imported-library identity, structure layout, alignment, and return-code handling. A private Sony SDK is not an assumed dependency.

For this downstream, AGC is the native backend beneath PS5 RADV. Direct-AGC Compute and private Vulkan-resource sharing are separate unverified proposals. Completion, memory, and ownership guarantees still apply.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Where the list comes from, and why it is trustworthy](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#where-the-list-comes-from-and-why-it-is-trustworthy)
- [The event queue: how a title learns a flip happened](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#the-event-queue-how-a-title-learns-a-flip-happened)
- [Submitting more than one stream at a time](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#submitting-more-than-one-stream-at-a-time)
- [Dispatch](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#dispatch)
- [The register defaults are versioned](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#the-register-defaults-are-versioned)
- [Using this list](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_ENTRY_POINTS.md#using-this-list)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="agc-entry-points-the-consoles-titles-import"></a>
<a id="where-the-list-comes-from-and-why-it-is-trustworthy"></a>
<a id="the-event-queue-how-a-title-learns-a-flip-happened"></a>
<a id="submitting-more-than-one-stream-at-a-time"></a>
<a id="dispatch"></a>
<a id="the-register-defaults-are-versioned"></a>
<a id="using-this-list"></a>
