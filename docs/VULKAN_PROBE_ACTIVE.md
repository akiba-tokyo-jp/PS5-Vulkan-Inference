# Current downstream status

This page describes PS5 Vulkan Inference, the derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The imported
upstream active page is [historical context](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_PROBE_ACTIVE.md),
not this fork's task queue.

## Current task: PC-only follow-up complete, native admission prohibited

The owner's current instruction prohibits every PS5 operation and CI. The
[remaining 27-candidate follow-up](experiments/pc-remaining-work-20261023.md)
and [JSON rollup](experiments/pc-remaining-work-20261023.json) now record completed
PC work on independent `pc-next/*` branches, integrated on
`pc-next/combined-followup`. All 27 IDs have actual bounded PC evidence and
explicit dispositions. The earlier
[51-candidate report](experiments/driver-development-offline-coverage-20261023.md)
remains the historical control. This does not admit unimplemented public
AGC/HIP/CUDA-compatible backends or turn CPU policy models into native drivers.

The final PC-tooling source `d24991a1113353ae67a83878461a41d04f9c3859` passed 248 manual utility tests
normally and 248 under `python -O`, with no skips. A fresh complete
control archive rebuilt all 704 occurrences at clean source `f8a8c2a8fd76b9879052812320141f6573d36b39`, whose 232
utility checks had passed in each mode before preparation. All four explicit combined profiles
passed both stages, ABI 3/source/object/strong-symbol/cache binding, ordered
archive checks and every selected-body comparison. Eight standalone minimal or
corpus artifacts linked, packaged and passed static reinspection with the corrected bound host-tool/DLL and exact fixture-matrix admission. Target artifacts
were never executed; no native speedup or model-quality gain is assigned.

The new runtime-source delta among these 27 IDs is separately selected C09
bounded recomputation, including its mandatory constraint correction. Other work
hardens maintained PC tools, exercises real compiler/winsys source, retains
existing mechanisms, or supplies executable bounded prototypes where native
ownership/public ABI contracts are missing. The three earlier combined recipes
remain unchanged controls. C09 and other unqualified candidates remain outside
main's native-qualified source selection and client activation.

PS5 connections, health queries, service/title operations, target execution,
application relinks/changes, deployment and CI were zero. Persistent caches
remain disabled. Historical failed LLM CPU-reference quality and unresolved
latency intervals are preserved. No live-service state was queried in this task.

## Historical bounded native revalidation

The following restoration and service statements belong to the recorded native
test series. They are not a new health query or a claim about live service state
during the offline task.

The [current-profile report](experiments/current-driver-revalidation.md) and
[selected measurements](experiments/current-driver-revalidation-results.json)
record completed short functional and fixed statistical cohorts. The original
SELF has been restored in full, startup numerical admission passes, and the
native/gateway services are ready and idle. A fresh lazy model-load state is
recorded explicitly in the report. No new MOSS generation or CI was requested.

Both 30-minute continuous-submission soaks passed. The separate repeated-lifetime
case remains unqualified after an owner-reported power-off of undetermined
cause; two later 60-second lifecycle cases passed without replacing that gate.
The unchanged temporary compatibility runtime was restored once with explicit
owner authorization, followed by fresh boot/service guards and restoration of
the project's existing title mapping. No firmware or registration changed.

All six expanded LLM pairs have exact GPU A/B equality across 46,656,000 values.
Only the short Q8 case meets the CPU-reference gate; the other five fail equally
on both driver profiles. Explicit float-control comparisons pass within their
bounded modes and vectors. Same-profile cache reuse passes, but shared compiler
profile UUIDs fail the cache-release gate and production caches remain disabled.

The 15 cumulative-versus-combined pairs reduce completed-fence query equivalent
medians from 350.306 ns to 31.585 ns, a paired 90.953% time reduction. In the
42-metric simultaneous family, 35 metrics qualify within a 5% time-increase
boundary, seven remain inconclusive, and no regression above 5% is established.
Four of six prior focused tails qualify. This is a query microbenchmark, not a
whole-inference speed claim. The completed individual-profile/matrix cohorts
and their exact statistical outcomes are in
[the performance record](experiments/current-driver-revalidation-performance.json).
An initial missing-diagnostic H1 failure is retained separately from the
replacement fixed cohort. Source integration and default activation remain
separate from these bounded qualification results.

## Shared completion work

The correctness branch rechecks the submitted sequence around marker sampling.
The qualification branch adds an optional cached-completion return for an idle
queue. Both use the same correctness fix and pinned Mesa source.

Five independent standalone A/B pairs and two 30-minute soaks completed. Integer,
copy, and reference GEMM readbacks passed. MOSS's 12 images were identical and
warm pool use remained constant. Its candidate median, 44.839260 seconds, is
effectively unchanged from the existing 44.839066-second measurement.

The small LLM's complete GPU A/B logits match. Its CPU-reference NRMSE is
1.159915%, failing the predeclared 1% limit identically on both arms. A p95
outlier also prevents a strict tail non-regression claim. The idle fast path
is default off and unadopted. See the [full qualification report](experiments/submit-wait-qualification.md).

## Restoration before the current revalidation

Before the current follow-on, the original MOSS SELF was restored and read back
byte-for-byte. Its startup
numerical admission passed; native and gateway services were ready with zero
queued/running jobs and no fault retention. The process was freshly restarted,
with model weights not loaded and health `gpu_verified=false` in that initial
state. First generation will reload weights.

## Shared compiler development

H1 selects packed-half values before redundant F32 conversions, allowing the
existing supported mixed FMA. H3's compiler arm revisits late invariant
addressing using conservative Mesa LICM. Each independent candidate completed
five alternating native launch pairs with exact matrix results and no observed
resource growth. Added half-encoding diagnostics also passed. Both require
explicit profile selection. Their shared source is integrated on main. The small
LLM's exact driver delta passes, while its unchanged
CPU-reference NRMSE gate still fails. Full MOSS results and restoration are in
the [compiler qualification report](experiments/hardware-compiler-qualification.md).

Wave32/64 performance reverses by matrix shape, so no global wave override is
selected. Required cache/barrier/queue behavior remains intact. Persistent-cache
acceleration is deferred under the existing MOSS disable policy; experimental
compiler tests isolate caches before initialization. No CI or GitHub Actions
was started. Main carries the integrated selectable source and selected
evidence; the linked `experiment/hw-*` branches retain independent comparisons.

The owner-requested combined H1+H3 driver has its own longer-batch five-pair
minimal series and fresh MOSS/LLM controls, recorded in the compiler report.
Individual and combined options are retained for future client qualification;
a small model or absent MOSS gain cannot characterize every LLM. The final
original-service restoration includes this additional series.

## Shared-driver integration decision

Standalone driver improvement and non-regression are the merge criteria. The
cumulative profile combines H1/H3 with cached idle completion; its own generic
suite measures compute, copy, dispatch, fences, timeouts, fragmentation and
concurrent submission before the LLM client regression. MOSS application tuning
belongs to its own development work and is not a driver adoption gate.
See the [current cumulative report](experiments/hardware-cumulative-idle.md)
and [client contract](driver_integration_contract.md). Source integration does
not silently enable every profile or claim all tail/client gates passed.

## Remaining qualifications

Full CTS for these artifacts, larger production LLMs, model/context coverage
beyond the fixed six cases, other console revisions/firmware, multi-console
execution, and long lifetime stability are unproved.
Other catalog branches remain plans unless their own implementation/evidence
says otherwise. Future work requires its own scoped experiment and acceptance.
