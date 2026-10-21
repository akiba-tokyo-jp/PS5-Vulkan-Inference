# R37: flush colour targets only in memory the application has mapped

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r37-mapped-flush/README.md).

## Purpose

Restrict CPU-facing target flush work to relevant mapped memory while preserving GPU/host visibility guarantees.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [archive.txt](archive.txt): retained source record or case helper.
- [baseline-archive.txt](baseline-archive.txt): retained source record or case helper.
- [baseline.txt](baseline.txt): retained source record or case helper.
- [candidate.txt](candidate.txt): retained source record or case helper.
- [tests.py](tests.py): retained source record or case helper.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="who-reads-a-target-on-the-cpu"></a>
<a id="verification"></a>
<a id="r38-a-bounded-spin-before-the-marker-polls-first-sleep"></a>
