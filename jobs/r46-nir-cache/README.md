# R46: land the internal NIR shader cache

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r46-nir-cache/README.md).

## Purpose

Internal NIR cache reuse needs versioned serialization, compiler identity, corruption handling, and exact restored packages.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [archive.txt](archive.txt): retained source record or case helper.
- [baseline.txt](baseline.txt): retained source record or case helper.
- [cold.txt](cold.txt): retained source record or case helper.
- [warm.txt](warm.txt): retained source record or case helper.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.
