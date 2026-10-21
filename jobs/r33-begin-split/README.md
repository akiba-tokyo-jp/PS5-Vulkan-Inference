# R33: what a vkBeginCommandBuffer spends its time on

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r33-begin-split/README.md).

## Purpose

Measure command-buffer begin/reset and submission-split costs without changing dependency semantics.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

The retained implementation and detailed case narrative are linked in the
original upstream record; this directory does not itself contain a fresh test.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="the-instrument"></a>
<a id="console-result-2026-09-23-trimmed-r32-fixture-profiling-on"></a>
<a id="r34-the-report-write-is-the-stall-and-a-system-call-costs-20-us"></a>
<a id="r36-the-profile-is-nearly-free-and-the-first-trustworthy-split"></a>
