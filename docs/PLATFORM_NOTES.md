# Native platform boundaries

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PLATFORM_NOTES.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited platform layer handles public SDK declarations, libc behavior, imports, memory mappings, and loader constraints. PS5 native execution is not a Linux amdgpu/KFD environment or a Windows desktop graphics stack.

Treat structure layout, calling conventions, stat/fstat behavior, locale, threading, and unavailable system APIs as tested contracts. Keep native compatibility stubs scoped; a fallback returning an error must not silently pretend an unsupported operation succeeded.

Static driver/archive delivery, Direct memory, GPU address rules, cache visibility, and ordinary title lifecycle remain part of application integration. Preserve these differences when reusing Mesa or GGML code.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Loader and runtime](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PLATFORM_NOTES.md#loader-and-runtime)
- [Filesystem](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PLATFORM_NOTES.md#filesystem)
- [Home-screen presentation](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PLATFORM_NOTES.md#home-screen-presentation)
- [Application capabilities](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PLATFORM_NOTES.md#application-capabilities)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="platform-constraints"></a>
<a id="loader-and-runtime"></a>
<a id="filesystem"></a>
<a id="home-screen-presentation"></a>
<a id="application-capabilities"></a>
