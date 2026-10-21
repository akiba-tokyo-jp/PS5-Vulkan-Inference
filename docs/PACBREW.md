# Optional PacBrew dependency path

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PACBREW.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited optional PacBrew route extracts selected public homebrew ports into an ignored dependency cache. It is separate from the pinned SDK and native inference qualification inputs.

Keep release/archive verification, target prefixes, and each dependency's license intact. Do not install globally or assume an optional library replaces the platform ABI required by a native title.

A package being available does not prove PS5 inference compatibility or enable ROCm/HIP. Use optional ports only for a concrete, scoped requirement with its own build and native evidence.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Select a library](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PACBREW.md#select-a-library)
- [Libraries without `pkg-config`](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PACBREW.md#libraries-without-pkg-config)
- [Reproducibility and scope](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PACBREW.md#reproducibility-and-scope)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="pacbrew-dependencies"></a>
<a id="select-a-library"></a>
<a id="libraries-without-pkg-config"></a>
<a id="reproducibility-and-scope"></a>
