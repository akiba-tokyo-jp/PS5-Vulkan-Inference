# Vulkan conformance evidence boundaries

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream project ran a pinned Vulkan CTS on its PS5 RADV port. Its reported second full run contained 1,569,390 passes, 1,350,306 unsupported cases, 60 quality warnings, and one interrupted/crash record. Those are attributed historical upstream results.

An advertised Vulkan version, a targeted CTS pass, and a complete certified conformance submission are different claims. Unsupported cases need feature/platform explanations, and quality warnings or interrupted cases must not disappear from summaries.

This downstream has not run full CTS for the completion experiment's artifacts. Minimal compute tests, application output equality, and bounded soaks do not replace that qualification. CI remains prohibited.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [What is claimed, and what is not](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#what-is-claimed-and-what-is-not)
- [The plan: semantic validation after rung 1.0](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#the-plan-semantic-validation-after-rung-10)
- [Pin](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#pin)
- [The harness runs on the host first](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#the-harness-runs-on-the-host-first)
- [The CTS on the console, against RADV](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#the-cts-on-the-console-against-radv)
- [Why this is not a small task](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#why-this-is-not-a-small-task)
- [How a run is accepted](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#how-a-run-is-accepted)
- [Provenance](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CTS.md#provenance)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="conformance-testing-phase-e1"></a>
<a id="what-is-claimed-and-what-is-not"></a>
<a id="the-plan-semantic-validation-after-rung-10"></a>
<a id="selection-filter-do-not-hope"></a>
<a id="order-the-smallest-groups-first"></a>
<a id="every-result-is-one-of-four-things"></a>
<a id="triage-from-a-fail-to-a-regression-test"></a>
<a id="what-the-cts-does-and-does-not-replace"></a>
<a id="pitfalls"></a>
<a id="completion-criterion"></a>
<a id="pin"></a>
<a id="the-harness-runs-on-the-host-first"></a>
<a id="the-cts-on-the-console-against-radv"></a>
<a id="why-this-is-not-a-small-task"></a>
<a id="pieces"></a>
<a id="pitfalls-the-reference-project-already-hit"></a>
<a id="how-a-run-is-accepted"></a>
<a id="provenance"></a>
