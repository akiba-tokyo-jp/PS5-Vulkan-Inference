# Manual workflow recipes

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Begin with source status, exact pins, and the current experiment's scope. Select the implementation branch explicitly before following a runner recipe; main can publish documentation without carrying the experimental code.

Build/link with explicit source, SDK, archive, output, and fixture paths. Perform focused static/host checks manually, then bounded native tests only when authorized. Keep warmup, cache state, and per-process launch counts separate.

For failures, preserve evidence and restore the matching original artifact through the ordinary lifecycle. Do not use a shell one-liner that deploys, launches, benchmarks, and force-closes without intermediate ownership/completion checks. CI and automatic workflow dispatch remain prohibited.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Persistent files under `/download0`](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#persistent-files-under-download0)
- [Controller input](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#controller-input)
- [Networking and TLS](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#networking-and-tls)
- [AudioOut](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#audioout)
- [SDL](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#sdl)
- [Adding a native library](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/RECIPES.md#adding-a-native-library)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="capability-recipes"></a>
<a id="persistent-files-under-download0"></a>
<a id="controller-input"></a>
<a id="networking-and-tls"></a>
<a id="audioout"></a>
<a id="sdl"></a>
<a id="adding-a-native-library"></a>
