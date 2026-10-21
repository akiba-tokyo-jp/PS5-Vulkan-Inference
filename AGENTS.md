# Instructions for this downstream repository

This repository is an unofficial derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Read
[UPSTREAM.md](UPSTREAM.md) for attribution. The task in the human prompt is the
assignment; imported graphics roadmaps and old run logs are context.

## Read order

1. This file.
2. [README.md](README.md) and [DOWNSTREAM.md](DOWNSTREAM.md).
3. [docs/VULKAN_PROBE_PLAN.md](docs/VULKAN_PROBE_PLAN.md) for driver invariants.
4. [docs/VULKAN_PROBE_ACTIVE.md](docs/VULKAN_PROBE_ACTIVE.md) for current status.
5. The specific guide from [docs/README.md](docs/README.md) needed for the task.

Historical upstream references identify their source commit. Do not start
Dolphin, game, CTS, or deployment work merely because an imported page lists it.
Use summaries and source references for status; do not read every historical
log merely to answer whether a current gate passed.

## Language and provenance

Write project-authored documentation, diagrams, comments, user-facing program
messages, and new commit/PR descriptions in English. Converse with the owner
in their preferred language. Keep API names, measured values, source pins,
legal notices, and immutable experimental baselines intact.

Credit upstream implementation and measurements explicitly. Distinguish source
inspection, host checks, native execution, quality acceptance, and estimates.
Preserve the failed LLM CPU-reference NRMSE gate and unresolved tail intervals.
Exact GPU A/B equality is a driver-delta result, not broad model-quality proof.
Selectable source integration does not imply universal default activation.

## Branches and edits

Use one branch per independent improvement and preserve its common control.
Main integrates accepted selectable shared-driver source and maintained
documentation. Keep each unqualified implementation and its control on an
independent branch. Standalone driver benefit and non-regression determine
source acceptance; unchanged MOSS generation time is not a veto. Keep source
integration separate from default activation and full-client quality acceptance. Never rewrite published history or baseline tags.
Check the existing worktree before editing and retain unrelated user changes.

Keep current results in the active status and qualification report, stable
requirements in the specification, and raw immutable evidence in its original
files. Historical source detail remains available at the imported commit.
Do not silently alter old measurements to make a new candidate appear faster.

## CI prohibition

GitHub Actions must remain disabled. Never dispatch a workflow, run `make ci`,
or start any other CI. Manual, focused host builds/checks are permitted for the
authorized task. Documentation changes need language/link/provenance checks,
not GPU execution or application performance reruns.

Before a push, verify repository privacy, disabled Actions, and the outgoing
files. Never publish raw prompts, credentials or credential hashes, addresses,
model weights, runtime binaries, console dumps, proprietary SDK content, or
ignored local files. Preserve third-party licenses and per-file SPDX notices.

## Authorized driver development

The owner previously confirmed MOSS completion and authorized bounded shared
Vulkan/RADV driver development and verification. That authorization does not
make console operations necessary for unrelated documentation work. Start a
new implementation test with a standalone, model-independent Vulkan fixture.
Application-specific FFN/kernel tuning is a separate scope.

Require an idle GPU, one identified native title, exact expected artifacts,
successful fences before resource reuse, and durable captured results. Never
overlap GPU titles. Use normal registered-title launch and ordinary shutdown.
Uncertain submit/wait completion retains the resource graph for normal OS close.
Do not use Unix force-kill, ptrace, deliberate invalid PM4/hangs, manual GPU
release/reset, firmware changes, system registration changes, or speculative
automatic retries of ambiguous operations.

Preserve the original application artifact and settings. After testing, restore
the original SELF, validate its numerical admission, owner identity and idle
native/gateway state, and disclose a fresh lazy-load state when applicable.
Keep host success separate from console success and completed tests separate
from accepted optimizations.

## Work organization

Complete the authorized task and report concrete results and limitations.
Batch documentation edits and run checks appropriate to the change. Do not
spawn sub-agents or delegate work unless the owner or applicable instructions
explicitly authorize that organization.
