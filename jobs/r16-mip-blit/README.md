# R16 water-texture mip blit — accepted on PS5

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r16-mip-blit/README.md).

## Purpose

Generate and sample lower texture mips with linear same-image blits, checking both stored texels and full-frame sampling.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [candidate-archive.txt](candidate-archive.txt): retained source record or case helper.
- [host-check-before.txt](host-check-before.txt): retained source record or case helper.
- [host-check.txt](host-check.txt): retained source record or case helper.
- [oracle.txt](oracle.txt): retained source record or case helper.
- [queue.txt](queue.txt): retained source record or case helper.
- [restored-base.txt](restored-base.txt): retained source record or case helper.
- [validation.txt](validation.txt): retained source record or case helper.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="failed-hardware-run-and-correction"></a>
<a id="host-verification-before-resumption"></a>
<a id="reproduction"></a>
<a id="2026-09-22--corrected-hardware-acceptance"></a>
