# Historical platform blockers

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BLOCKERS.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The upstream ledger records refused loader paths, unresolved native contracts, measured failures, and later corrections. Its entries describe different revisions and dates; an older open item is not automatically a current defect.

Classify a proposed change by its actual blocker: source/build, loader/ABI, native memory, command encoding, synchronization, shader behavior, or validation quality. Reproduce the smallest relevant case rather than inferring a cause from a game symptom.

Use the current downstream status for today's acceptance. Its known limits include the LLM CPU-reference NRMSE failure, unresolved tail non-regression, and missing full-artifact CTS/production-model coverage.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [The method, one mechanism a round](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BLOCKERS.md#the-method-one-mechanism-a-round)
- [Mechanism log](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BLOCKERS.md#mechanism-log)
- [What each blocker needs](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BLOCKERS.md#what-each-blocker-needs)
- [ps5-opengl-sdk-0.3.0: what it unlocks, and what moving to it costs](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/BLOCKERS.md#ps5-opengl-sdk-030-what-it-unlocks-and-what-moving-to-it-costs)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="the-blockers-after-rung-10"></a>
<a id="the-method-one-mechanism-a-round"></a>
<a id="mechanism-log"></a>
<a id="what-each-blocker-needs"></a>
<a id="ps5-opengl-sdk-030-what-it-unlocks-and-what-moving-to-it-costs"></a>
