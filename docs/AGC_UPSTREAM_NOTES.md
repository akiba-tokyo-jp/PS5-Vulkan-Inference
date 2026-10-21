# Public AGC research references

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The inherited research compares public AGC/OpenGL/compiler material with measured PS5 command and resource behavior. Public names and source examples are hypotheses until their concrete PS5 paths are exercised.

Shader packages, register tables, resource descriptors, cache events, and native pointer conventions require their own evidence. PS4 GNM layouts and code objects cannot be assumed compatible with PS5 metadata.

Use these notes to locate original interfaces and measurements. Keep the downstream default on RADV; any limited native alternative needs an identical-kernel comparison and a documented public ABI/ownership contract.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [What the repository is](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#what-the-repository-is)
- [Verified here: the tile swizzle equations](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#verified-here-the-tile-swizzle-equations)
- [Corroborated: constants and disciplines this driver already has](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#corroborated-constants-and-disciplines-this-driver-already-has)
- [New capability the driver does not use: AGC's own resource-slot table](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#new-capability-the-driver-does-not-use-agcs-own-resource-slot-table)
- [Not the CTS reference](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#not-the-cts-reference)
- [Ranked work this opens (each with its gate)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#ranked-work-this-opens-each-with-its-gate)
- [What does not transfer](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/AGC_UPSTREAM_NOTES.md#what-does-not-transfer)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="upstream-agc-sources-mkwii-ps5-and-its-dependencies-checked-against-this-driver"></a>
<a id="what-the-repository-is"></a>
<a id="verified-here-the-tile-swizzle-equations"></a>
<a id="corroborated-constants-and-disciplines-this-driver-already-has"></a>
<a id="new-capability-the-driver-does-not-use-agcs-own-resource-slot-table"></a>
<a id="not-the-cts-reference"></a>
<a id="ranked-work-this-opens-each-with-its-gate"></a>
<a id="what-does-not-transfer"></a>
