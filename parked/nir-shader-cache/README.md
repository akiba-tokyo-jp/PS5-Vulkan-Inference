# Internal NIR shader caching — pending console validation

This page documents inherited parked material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/parked/nir-shader-cache/README.md).

## Purpose

The parked internal-NIR candidate is historical and unqualified at that snapshot; preserve its distinction from later cache work.

## Evidence status

Historical parked candidate. Do not apply it or claim console acceptance from its presence.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [archive.txt](archive.txt): retained source record or case helper.
- [check.py](check.py): retained source record or case helper.
- [driver.patch](driver.patch): retained source record or case helper.
- [gates.txt](gates.txt): retained source record or case helper.
- [host-check.txt](host-check.txt): retained source record or case helper.
- [host-suite.txt](host-suite.txt): retained source record or case helper.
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


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="landed-r46"></a>
