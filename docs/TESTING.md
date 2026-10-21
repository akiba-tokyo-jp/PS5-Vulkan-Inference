# Manual validation and evidence review

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Select checks based on the change. Documentation needs English prose, relative-link/anchor validation, source attribution, unchanged measurement data, and no private material. It does not need new GPU execution.

Implementation needs appropriate manual compile/ABI/static checks, model-independent native readbacks, timeouts/concurrency/resource-lifetime tests, and unchanged-application regression. Keep host, console, and quality gates separate.

For performance, preserve warmups, cache conditions, launch order, independent sample counts, all tail observations, and predeclared numerical thresholds. A failed gate remains failed even if A/B output equality passes.

GitHub Actions, workflow dispatch, other CI, and make ci are prohibited. Inherited CI scripts are source references, not commands to run. Never deliberately hang/reset the GPU or release resources after ambiguous completion.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Commands](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md#commands)
- [Unit-test policy](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md#unit-test-policy)
- [Host integration tests](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md#host-integration-tests)
- [PS5 integration validation](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md#ps5-integration-validation)
- [Adding tests](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TESTING.md#adding-tests)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="testing"></a>
<a id="commands"></a>
<a id="unit-test-policy"></a>
<a id="host-integration-tests"></a>
<a id="ps5-integration-validation"></a>
<a id="adding-tests"></a>
