# Instructions for this downstream repository

Write project-authored documentation, diagrams, comments, user-facing program
messages, and new commit/PR descriptions in English. Converse with the owner in
their preferred language. Keep API names, measured values, source pins, legal
notices, and immutable experimental baselines intact.

## Current baseline and navigation

This repository is an unofficial downstream derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan)
(`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`) and
[mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa)
(`1ba9874f478657ccf6da72ce55f0260164cc0bd0`). Read [UPSTREAM.md](UPSTREAM.md)
and [DOWNSTREAM.md](DOWNSTREAM.md) for attribution and layer boundaries.

`main` integrates selectable shared PS5 Mesa/RADV driver profiles built via
[`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) against the
[driver integration contract](docs/driver_integration_contract.md). The current
full cumulative profile is **`cumulative-compute-gl2-cache`** (combining
completion-snapshot correctness, sequence-checked idle completion, `H1`
packed-half select, `H3` conservative late LICM, lightweight `BOTTOM_OF_PIPE_TS`
completion `GCR` + mid-chain `GL2` retention, non-graphics compute queue
CB/DB/EOP elision + barrier `GL2` retention, and opt-in Blake3
`RADV_PS5_PROFILE_CACHE_ID`-isolated persistent `disk_cache` /
`VkPipelineCache` UUIDs).

Complete historical progression, statistical cohorts, and excluded trials live
in [docs/VULKAN_PROBE_ACTIVE.md](docs/VULKAN_PROBE_ACTIVE.md),
[docs/experiments/current-driver-revalidation.md](docs/experiments/current-driver-revalidation.md),
and [docs/README.md](docs/README.md). Read
[docs/VULKAN_PROBE_PLAN.md](docs/VULKAN_PROBE_PLAN.md) for driver invariants.
Do not start Dolphin, game, CTS, or deployment work merely because an imported
upstream page lists it.

## Evidence, branches, and edits

* Credit upstream implementation and measurements explicitly. Distinguish source
  inspection, host checks, native execution, quality acceptance, and estimates.
* Preserve the failed Small-LLM CPU-reference NRMSE gate (`1.159915% > 1%` / 5
  of 6 expanded cases) and unresolved tail intervals. Exact GPU A/B equality is
  a driver-delta result, not broad model-quality proof.
* Keep one branch per independent experimental factor with an immutable common
  control (`experiment/hw-*`, `fix/*`). Standalone driver benefit and bounded
  non-regression determine source acceptance; unchanged MOSS whole-image time is
  not a veto. Selectable source integration does not imply universal default
  activation, and un-scoped persistent caches stay disabled whenever
  `RADV_PS5_PROFILE_CACHE_ID` is unset.
* Never rewrite published history or baseline tags (`ai-gpu-experiments-v1`),
  and never silently alter old measurements to make a new candidate appear
  faster. Check the existing worktree before editing and retain unrelated user
  changes.

## CI prohibition and public-release hygiene

GitHub Actions must remain disabled (`enabled: false`). Never dispatch a
workflow, run `make ci`, or start any other CI. Manual, focused host checks are
permitted for the authorized task; documentation edits need link/provenance
checks rather than console GPU execution.

Before every commit or push to this public repository, verify disabled Actions
and inspect all outgoing files. Never publish raw prompts, credentials or
credential hashes, LAN/console addresses, local workstation paths, model
weights, runtime binaries, console dumps, proprietary SDK content, `*.private.*`
artifacts, or ignored local files. Preserve third-party licenses and per-file
SPDX notices.

## Native GPU verification invariants

Start any authorized new driver test with a standalone, model-independent Vulkan
fixture; application-specific FFN/kernel tuning belongs to the client. Require
an idle GPU, one identified native title, exact expected artifacts, successful
fences before resource reuse, and durable captured results. Never overlap GPU
titles. Use normal registered-title launch and ordinary OS shutdown; uncertain
submit/wait completion retains the resource graph until ordinary OS close. Do
not use Unix force-kill, ptrace, deliberate invalid PM4/hangs, manual GPU
release/reset, firmware/registration changes, or speculative automatic retries.

After console testing, restore the original application SELF and settings,
validate numerical admission, owner identity, and idle state, and disclose any
fresh lazy-load state.
