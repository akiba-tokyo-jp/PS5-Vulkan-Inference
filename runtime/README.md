# Source-generated native runtime companion

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../UPSTREAM.md).

The inherited title carries a generated `sce_module/libc.prx` companion where
the loader expects it. The source is `tooling/native/libc_builder.cpp` plus
the versioned manifests under `tooling/native/runtime/`; the generated binary
is ignored. Preserve BlackBearReloaded's source attribution and GPL notices.

## Contents and evidence

The builder emits small compatibility functions/initialization and loader
metadata for symbol bindings, types, sizes, imports, and segment layout. It
contains no copied console-runtime instructions or data. Observed API-surface
metadata is documented as such rather than represented as a full libc source.

The retained reproduction digest is:

```text
e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036
```

The original source/manifests reproduce this artifact. "Clean-room" is the
original author's characterization; reproducibility is not a separate audit of
their historical process. This documentation change does not rebuild or publish
the binary and does not create a new loader/firmware compatibility claim.

## Manual maintenance

The inherited `make libc` or `tools/rebuild-libc.sh` path generates the artifact;
the local checksum file can verify it. Use the matching pinned toolchain and
inspect ELF/import/initializer changes with focused checks before any authorized
native use. Do not invoke CI or commit the generated module.

See [runtime boundaries](../docs/RUNTIME_SHIM.md), [native tooling](../docs/NATIVE_TOOLING.md),
and the [original runtime record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/runtime/README.md).
