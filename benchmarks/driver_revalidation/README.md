# Manual current-driver revalidation

These fixtures derive from the project's native Vulkan and LLM qualification
harnesses. They change test coverage and sample counts, preserving driver
optimizations and MOSS. Hardware fixtures use the existing opt-in executable-byte
diagnostic in matched driver archives; that diagnostic changes no GPU arithmetic
or submission/completion behavior.
Keep the source and profile pins in the
[experiment record](../../docs/experiments/current-driver-revalidation.md).

`build.ps1` prepares an immutable source/recipe snapshot and links one native
title with an explicitly supplied archive. Modes are:

- `tail`: 101 warm dispatch, copy and reference-GEMM observations per condition;
  the separate hardware matrix keeps its original five warm batches.
- `lifetime`: repeat real pipeline creation, half/synthetic matrix execution,
  half-encoding diagnostics and resource destruction for the permit's bounded
  duration. Query driver allocation bytes and available direct-memory extent
  after completed cycles. Driver budget queries alone do not detect every leak.
  A separately labeled short-duration case provides only bounded functional
  and resource coverage. It cannot satisfy an uncompleted 1,800-second gate;
  retain the requested duration and actual cycle count in every result.
- `cache`: request disk caching in a dedicated per-profile namespace, serialize
  an application pipeline cache, reload after normal title close/restart and
  check rejection of an incompatible UUID. Never share namespaces across
  compiler profiles or activate these settings in the original application.
- `precision`: use the eight explicit float-control modules generated and
  validated by `generate_float_controls.py`. Query support first, run Wave32
  and Wave64, preserve complete output vectors, and retain the strict CPU
  reference for the preserve/RTE cases. Other cases require full A/B vector
  comparison with NaN classification separated from NaN payloads. These
  samples do not exhaust every valid shader, operand pair or float mode.

All four hardware modes require the binary executable-representation diagnostic.
Build the driver with `build_profile.py --capture-isa` and supply its matching
manifest through `-RadvProfileManifest`, or leave the manifest next to the
archive as `manifest.private.json`. The builder checks `capture_isa=true` and
the archive hash before creating output. This admission check is separate from
native confirmation that actual shader bytes can be retrieved.

`build_llm.ps1` uses the same pinned llama.cpp libraries and a parameterized
copy of the existing fixture. Supply immutable model identity, context, prefill
and decode counts. Three GPU rounds (one warmup, two measured) and one
teacher-forced CPU round retain complete logits. Larger contexts repeat the
fixed test token sequence; they are driver/KV regression coverage, not a
language-quality dataset or production throughput certification.

`analyze_tails.py` accepts only the predeclared 15 independent alternating
launch pairs and complete 101-warm-observation logs. It reports ordinary and
simultaneous Bonferroni Student t intervals without dropping outliers. A manual
`check_analysis.py` invocation checks numerical reference quantiles and the
distinct non-inferior, regression and inconclusive outcomes.
`analyze_profile_blocks.py` separately reads the fixed 15 four-profile blocks,
verifies normal-close receipts and retains the actual launch order. It reports
42-metric simultaneous intervals within each profile/control contrast, without
claiming familywise coverage across the three contrasts together.
`analyze_cache.py` checks same-profile serialized inputs, restart feedback and
incompatible UUID rejection separately from compiler-profile release identity.
A rejected cache must serialize byte-for-byte like an independently created
empty cache; the standard header length alone does not define that blob's size.
Use `--case-suffix a02` for the corrected fixture's separate cold/restart cases.
A single cold/restart pair does not qualify a statistical cache speedup.
`analyze_hardware_blocks.py` reuses the existing bounded ISA decoder on those
same block logs and compares all 24 matrix timing conditions with 15 paired
launch medians. Raw binaries/disassembly stay in the supplied private output
directory. Its simultaneous intervals cover the 24 matrix metrics within one
contrast, separately from the 42 generic metrics and other profile contrasts.
Both block analyzers accept `--case-prefix reval-block-v2` for a separately
declared replacement cohort. Never mix an incomplete original attempt into its
15 blocks or silently relabel a failed native case as passed.
For a documented technical interruption, both accept an explicit per-block
replacement such as `--block-prefix-override 9=reval-block-v2r`. Declare the
replacement before inspecting effects, retain every original partial result
separately, keep the fixed block count and order, and publish the override map.
The option never changes warmups, thresholds or statistical sample size.
An identified slot with no GPU permit and no timing samples can instead use
`--case-prefix-override 12-b=reval-block-v2r` after its failed native attempt is
normally closed and retained. Publish that override and the interruption in
launch order. Case overrides take precedence over block overrides; neither
option excuses dropping a measured regression or rerunning uncertain GPU work.

Builders and analyzers never deploy, launch a console, register a title or run
CI. Native operation uses the existing exact-owner, one-use permit, proven
fence, durable log and normal OS-close procedure. Admit filesystem capacity
before vector writes; archive only identified, normally closed output files
after exact host readback. On uncertain completion retain the whole graph for
ordinary OS closure. Restore the saved original SELF and services after the
series. Raw vectors, models, caches, credentials and native artifacts stay private.
