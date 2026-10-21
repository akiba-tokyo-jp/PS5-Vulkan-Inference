# Interpreting historical CTS gaps

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream gap ledger assigns failures and unsupported cases to native functionality, compiler behavior, feature exposure, or justified hardware/platform limits. A later correction can supersede an earlier entry; follow its exact revision and run identifiers.

Compare the PS5 profile with the same Mesa source on a reference backend before treating unsupported output as a hardware fact. A reference DRM-shim device is a diagnostic comparison, not console execution.

No gap is closed by this documentation rewrite. Downstream completion and inference results have a narrower scope and preserve their failed quality and latency acceptance gates.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Failures](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md#failures)
- [Not supported: gaps the port caused](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md#not-supported-gaps-the-port-caused)
- [Not supported: with a reason](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md#not-supported-with-a-reason)
- [Backlog](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md#backlog)
- [Order](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS_GAPS.md#order)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="cts-gaps-before-the-next-full-run"></a>
<a id="failures"></a>
<a id="not-supported-gaps-the-port-caused"></a>
<a id="not-supported-with-a-reason"></a>
<a id="backlog"></a>
<a id="order"></a>
