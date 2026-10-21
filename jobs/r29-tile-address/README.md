# R29: common tile-address evaluation

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r29-tile-address/README.md).

## Purpose

Validate tiled addresses against measured image storage and independent positional/readback checks.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [archive.txt](archive.txt): retained source record or case helper.
- [check-console.py](check-console.py): retained source record or case helper.
- [check.py](check.py): retained source record or case helper.
- [deployed-proof.txt](deployed-proof.txt): retained source record or case helper.
- [host-pixels.txt](host-pixels.txt): retained source record or case helper.
- [integer-deployed-proof.txt](integer-deployed-proof.txt): retained source record or case helper.
- [integer-filter.patch](integer-filter.patch): retained source record or case helper.
- [integer-regression.txt](integer-regression.txt): retained source record or case helper.
- [integer-replay.txt](integer-replay.txt): retained source record or case helper.
- [queue.txt](queue.txt): retained source record or case helper.
- [readback.txt](readback.txt): retained source record or case helper.
- [regression.txt](regression.txt): retained source record or case helper.
- [replay-integer.py](replay-integer.py): retained source record or case helper.
- [replay.py](replay.py): retained source record or case helper.
- [replay.txt](replay.txt): retained source record or case helper.

Additional captured files in this directory remain unchanged. Their original
meaning and artifact context are defined by the pinned source record.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.
