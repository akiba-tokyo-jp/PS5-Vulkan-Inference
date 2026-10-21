# Milestone 5A: inherited shader-compiler record

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_A.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Phase A studies on-console SPIR-V conversion through public compiler components and PS5 shader packaging. Its original build, ABI, module-link, and byte-comparison results belong to the upstream project.

Compiler execution, identical generated packages, valid native metadata, and successful draw/compute use are separate gates. Preserve source pins and library/runtime provenance rather than treating a shader compiler as an opaque proprietary SDK replacement.

This downstream keeps Mesa NIR/ACO pinned in the completion experiment and makes no new compiler-ISA improvement claim. Use the full original record for revision-specific implementation detail.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [2026-09-14: survey of the ps5-opengl SDK](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_A.md#2026-09-14-survey-of-the-ps5-opengl-sdk)
- [2026-09-14: A2, the C package writer matches the hardware-run packages](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_A.md#2026-09-14-a2-the-c-package-writer-matches-the-hardware-run-packages)
- [2026-09-14: A1, libpsbc.ps5.a built with this repository's payload SDK](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_A.md#2026-09-14-a1-libpsbcps5a-built-with-this-repositorys-payload-sdk)
- [2026-09-14: A3, the console compiles every probe shader byte for byte](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_A.md#2026-09-14-a3-the-console-compiles-every-probe-shader-byte-for-byte)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="milestone-5-phase-a-shader-compilation-on-the-console"></a>
<a id="2026-09-14-survey-of-the-ps5-opengl-sdk"></a>
<a id="2026-09-14-a2-the-c-package-writer-matches-the-hardware-run-packages"></a>
<a id="2026-09-14-a1-libpsbcps5a-built-with-this-repositorys-payload-sdk"></a>
<a id="triage-util_cpu_detect-passes-an-int-where-sysctl-writes-a-size_t"></a>
<a id="link-check-what-a-console-title-needs-beyond-the-archive"></a>
<a id="2026-09-14-a3-the-console-compiles-every-probe-shader-byte-for-byte"></a>
<a id="what-was-built"></a>
<a id="results-on-the-pc"></a>
<a id="result-on-the-console"></a>
<a id="findings"></a>
