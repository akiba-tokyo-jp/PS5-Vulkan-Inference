# Configuration and experiment manifests

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited Makefile and native tooling define title metadata, build inputs, asset options, runtime paths, and optional packaging. Inspect the versioned Makefile and configuration examples for exact supported variables instead of guessing a desktop setup.

Keep secrets and console addresses in ignored local configuration. A public manifest should identify source/toolchain/SDK/archive/SELF/shader versions, declared capability choices, pool budgets, precision, fixture identity, and cache conditions without disclosing private material.

Driver comparisons hold application, model, sampler, steps, LoRA/ControlNet, LLM context/batch/KV, and allocator policy constant. Runtime limits come from the deployed service contract; never reintroduce the older four-attempt MOSS trial limit.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Identity and metadata](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#identity-and-metadata)
- [One version everywhere](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#one-version-everywhere)
- [Game and media categories](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#game-and-media-categories)
- [Source and runtime conventions](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#source-and-runtime-conventions)
- [Optional build inputs](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#optional-build-inputs)
- [Persistent configuration](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/CONFIGURATION.md#persistent-configuration)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="application-configuration-and-versioning"></a>
<a id="identity-and-metadata"></a>
<a id="one-version-everywhere"></a>
<a id="game-and-media-categories"></a>
<a id="source-and-runtime-conventions"></a>
<a id="optional-build-inputs"></a>
<a id="persistent-configuration"></a>
