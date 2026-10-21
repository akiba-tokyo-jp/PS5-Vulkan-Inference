# Inherited shader-package validation

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../UPSTREAM.md).

The original canaries separate shader-file validation, native shader creation,
linking, command encoding, and live submission. A pass at an earlier stage does
not authorize or prove later GPU work. Full historical detail is in the
[original package record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/probes/SHADER_PACKAGES.md).

## Package checks

Validate ELF sections, `.shader_header`/`.shader_text`, native magic/version,
declared sizes, stage identity, and file checksums before calling native shader
creation. Preserve PS5 metadata and compiler provenance; a PS4 container or
SPIR-V module alone is not a ready PS5 package.

The inherited definition distinguishes vertex stage 2 and pixel stage 1.
Checksum entries associate a named stage with its expected FNV-1a-64 value.
This is a file-integrity check, not cryptographic authorization or shader safety.
Source-produced packages and rights-cleared inputs are required for new work.

## Commands, resources, and completion

GPU-dereferenced tables must reside in mapped Direct memory. Respect command
pointer advancement, bounds, table offsets, native initialization, required
barriers, and valid resource descriptors. Historical borrowed/split-asset
canaries are reference evidence, not a new dependency on proprietary binaries.

Live submission requires its own bounded, explicitly armed path, exact native
owner, checked resources, and successful completion/readback before release.
Keep faulting indirect-buffer paths excluded and never infer completion from
an unvalidated flip/marker. No shader package is rebuilt, submitted, or newly
qualified by this English documentation rewrite.

Current downstream compute modules and exact readbacks are described in
[the native qualification guide](../benchmarks/vulkan_qualification/README.md).
