# Optional native filesystem packages

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/FFPKG.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited build supports directory-style homebrew artifacts and optional filesystem-image packaging. These formats are distinct from signed retail packages or firmware installation.

Optional UFS2Tool and MkPFS inputs have their own pinned revisions and licenses. Preserve exact artifact/source provenance and loader-format checks; do not distribute proprietary modules, keys, models, or private captures inside a package.

Driver qualification uses the ordinary registered-title workflow and exact SELF identity. Repackaging does not establish GPU correctness, compatibility across loaders, or performance. See deployment and native tooling before any authorized use.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Compressed FFPFSC](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/FFPKG.md#compressed-ffpfsc)
- [UFS2 FFPKG](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/FFPKG.md#ufs2-ffpkg)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="build-output-formats"></a>
<a id="compressed-ffpfsc"></a>
<a id="ufs2-ffpkg"></a>
