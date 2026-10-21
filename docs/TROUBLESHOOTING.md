# Troubleshooting shared-driver experiments

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

First classify the failure: host compile/link, native ELF/import/ABI, artifact publication, ownership/launch, GPU submit/completion, readback, numerical quality, or measurement interpretation. Preserve the first error and exact input identities.

For a deployment mismatch, stop before launching. For an ambiguous launch/submit, do not automatically retry. For uncertain GPU completion, retain the full resource graph and use ordinary title shutdown; never force-kill or manually free in-flight allocations.

A protected MOSS runtime directory is not a reason to loosen its permissions for a public test model. Use the isolated title-root fixture path. A rotated engine log requires both retained segments, source identity/size/mtime checks, and continuity proof before analysis.

If a faster microbench leaves full-image time unchanged, report that outcome. If both drivers agree but fail a CPU-reference threshold, preserve both findings and investigate the reference/backend separately. See the qualification report for actual examples.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [The native toolchain is missing](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-native-toolchain-is-missing)
- [The generated `libc.prx` is missing or has the wrong hash](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-generated-libcprx-is-missing-or-has-the-wrong-hash)
- [The linker reports unresolved symbols](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-linker-reports-unresolved-symbols)
- [Native dependency bootstrap fails](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#native-dependency-bootstrap-fails)
- [Optional package setup fails](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#optional-package-setup-fails)
- [Mesa's Vulkan generators fail to import mako](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#mesas-vulkan-generators-fail-to-import-mako)
- [FTP deployment fails](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#ftp-deployment-fails)
- [The title does not appear](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-title-does-not-appear)
- [The icon, background, or selection audio does not update](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-icon-background-or-selection-audio-does-not-update)
- [The app immediately crashes](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#the-app-immediately-crashes)
- [`make lint` reports formatting or attribution](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#make-lint-reports-formatting-or-attribution)
- [`/download0` is missing](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/TROUBLESHOOTING.md#download0-is-missing)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="troubleshooting"></a>
<a id="the-native-toolchain-is-missing"></a>
<a id="the-generated-libcprx-is-missing-or-has-the-wrong-hash"></a>
<a id="the-linker-reports-unresolved-symbols"></a>
<a id="native-dependency-bootstrap-fails"></a>
<a id="optional-package-setup-fails"></a>
<a id="mesas-vulkan-generators-fail-to-import-mako"></a>
<a id="ftp-deployment-fails"></a>
<a id="the-title-does-not-appear"></a>
<a id="the-icon-background-or-selection-audio-does-not-update"></a>
<a id="the-app-immediately-crashes"></a>
<a id="make-lint-reports-formatting-or-attribution"></a>
<a id="download0-is-missing"></a>
