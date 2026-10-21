# R31: separate application, submission, polling and presentation time

This page documents inherited jobs material in PS5 Vulkan Inference, an
unofficial derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../UPSTREAM.md) and the
[complete original case record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/jobs/r31-frame-profile/README.md).

## Purpose

Separate application, submission, completion polling, and presentation timing instead of attributing all wall time to the GPU.

## Evidence status

Historical upstream regression material; no new run is claimed by this rewrite.
The original record retains detailed conditions, candidate history, commands,
artifact identities, and acceptance limits. Failed, corrected, host-only, and
console-tested records must remain distinguishable.

## Local record files

- [host-checks.txt](host-checks.txt): retained source record or case helper.

## Use in a downstream change

Select relevant cases only after inspecting their source and fault/refusal
status. Keep exact inputs, resource lifetime, completion, and output checks.
Do not automatically launch an inherited queue or run CI. The current shared
driver results and limits are in [the qualification report](../../docs/experiments/submit-wait-qualification.md); this
graphics record does not prove MOSS/LLM quality or a driver-wide speedup.


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="what-the-second-summary-line-reports"></a>
<a id="the-refresh-cadence-probe"></a>
<a id="host-verification"></a>
<a id="what-the-application-does-per-frame-read-from-the-port"></a>
<a id="not-yet-measured"></a>
<a id="console-results"></a>
<a id="the-measurement-that-invalidated-a-run"></a>
<a id="no-regression"></a>
<a id="what-is-still-open"></a>
<a id="the-display-is-60-hz-and-the-high-frame-rate-mode-is-refused"></a>
<a id="r32-the-draws-are-not-the-cost"></a>
