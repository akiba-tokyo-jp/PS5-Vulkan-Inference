# R25: depth state must end with the attachment

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r25-depth-detach/README.md).

## Purpose

Depth state must stop affecting draws when the attachment is detached; retain and verify the previous depth contents.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [after-deployed-proof.txt](after-deployed-proof.txt): retained source record or case helper.
- [after-readback.txt](after-readback.txt): retained source record or case helper.
- [after-summary.txt](after-summary.txt): retained source record or case helper.
- [before-deployed-proof.txt](before-deployed-proof.txt): retained source record or case helper.
- [before-readback.txt](before-readback.txt): retained source record or case helper.
- [before-summary.txt](before-summary.txt): retained source record or case helper.
- [check.py](check.py): retained source record or case helper.
- [gates.txt](gates.txt): retained source record or case helper.
- [queue.txt](queue.txt): retained source record or case helper.
- [replay-notes.txt](replay-notes.txt): retained source record or case helper.
- [replay.py](replay.py): retained source record or case helper.
- [stencil-readback.txt](stencil-readback.txt): retained source record or case helper.
- [stencil-summary.txt](stencil-summary.txt): retained source record or case helper.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.
