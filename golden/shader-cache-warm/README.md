# Shader cache warm probe

This page documents inherited golden material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/golden/shader-cache-warm/README.md).

## Purpose

Persistent compiler-output caching needs source/options identity, corruption recovery, and exact packages across process lifetimes.

## Evidence status

Historical upstream golden/reference captures. Their scope is the recorded artifact and cases, not a new downstream run.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [deployed-proof.txt](deployed-proof.txt): retained source record or case helper.
- [host-replay.txt](host-replay.txt): retained source record or case helper.
- [readback.txt](readback.txt): retained source record or case helper.

Additional captured files in this directory remain unchanged. Their original
meaning and artifact context are defined by the pinned source record.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="shader-cache-warm-probe--pid-201"></a>
