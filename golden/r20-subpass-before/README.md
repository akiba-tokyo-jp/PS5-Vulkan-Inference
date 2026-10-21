# R20 baseline: invalid readback interpretation

This page documents inherited golden material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/golden/r20-subpass-before/README.md).

## Purpose

Map both real attachments and decode their tiled storage; substituted expected writer values invalidate a readback claim.

## Evidence status

Historical failed or invalid baseline. Preserve the failure; this directory is not acceptance evidence.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [readback.txt](readback.txt): retained source record or case helper.

Additional captured files in this directory remain unchanged. Their original
meaning and artifact context are defined by the pinned source record.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.
