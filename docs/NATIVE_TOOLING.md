# Native cross-build and ELF tooling

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited toolchain compiles target application code, links a PIE with public SDK imports, converts it to the accepted PS5 ELF layout, and wraps it as a deterministic development SELF. Make/Bash orchestrate project-owned C/C++ format tools.

The measured downstream Windows recipes use explicit pinned tools, SDK, archives, source directories, and compatibility aliases. Keep the host shader generator's C++ runtime compatible; host libraries and target PS5 libraries are different inputs.

Record import providers, initializers, TLS/unwind behavior, segment/RELRO alignment, and artifact digests. The original runtime shim can be rebuilt from source/manifests; its digest is recorded in runtime/README.md. No extracted Sony runtime is required.

All builds/checks here are manual. Do not use inherited workflow automation or make ci. Toolchain upgrades and compiler/driver changes need a separate comparison rather than being mixed into a completion-path experiment.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Division of responsibility](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#division-of-responsibility)
- [Files](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#files)
- [Build the host utility manually](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#build-the-host-utility-manually)
- [Target C++ profile](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#target-c-profile)
- [Source quality](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#source-quality)
- [Build performance](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#build-performance)
- [Commands](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#commands)
- [Current hardware-validation baseline](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/NATIVE_TOOLING.md#current-hardware-validation-baseline)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="native-build-tooling"></a>
<a id="division-of-responsibility"></a>
<a id="files"></a>
<a id="build-the-host-utility-manually"></a>
<a id="target-c-profile"></a>
<a id="source-quality"></a>
<a id="build-performance"></a>
<a id="commands"></a>
<a id="current-hardware-validation-baseline"></a>
