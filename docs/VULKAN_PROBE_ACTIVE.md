# Current downstream status

This page describes PS5 Vulkan Inference, the derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The imported
upstream active page is [historical context](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_PROBE_ACTIVE.md),
not this fork's task queue.

## Current revalidation in progress

The [current-profile follow-on](experiments/current-driver-revalidation.md)
completed two separate 30-minute submission soaks with zero errors. Its
repeated-compiler case remains unqualified after 301 confirmed cycles and an
owner-reported console power-off of undetermined cause. Pre-reboot allocation,
resident-memory and temperature records were reviewed without identifying a
shutdown cause. Fresh read-only checks after the owner's restart confirm a new
boot, no native title and the expected installed test SELF at that observation.
Subsequent short tests are recorded below; the original application has not
yet been restored.
Use fresh session/owner admission before bounded functional tests; the former
launch context and rejected ordinary-close result cannot authorize a retry.
Another 30-minute lifetime run is deferred separately from short functional
coverage. No CI has run.

Fresh admission subsequently found the existing compatibility runtime unloaded.
After an initial automatic approval rejection, the owner explicitly authorized
restoration of the same unchanged temporary kernel/ShellCore runtime. It was
restored once, followed by fresh exact boot/service guards. The reboot-cleared
mapping for this project's existing title was also restored after a preflight
refused with zero native launch calls. No registration or firmware was changed.
The short cases then passed: control completed 14 cycles in 62.052222925 seconds
and cumulative completed 16 in 62.901110841 seconds, both with zero errors or
pending work, constant 6,307,840-byte driver allocation and verified ordinary
close. These are bounded functional results, not statistical speedup or
30-minute lifetime qualification. The revised cache round trips and explicit float pair subsequently passed;
compiler profiles share the same cache UUID, so persistent-cache activation
remains blocked. All six expanded LLM pairs completed: 46,656,000 GPU values
match exactly between profiles. The short Q8 CPU-reference case passes, while
the other five cases fail their reference gate identically on both profiles.
The functional observer stopped before all 30 cumulative-versus-combined
latency cases passed. Completed-fence query equivalent medians are 350.306 ns
and 31.585 ns, a paired 90.953% time reduction. Of 42 simultaneous generic
metrics, 35 qualify within the 5% boundary and seven remain inconclusive; no
regression above 5% is established. Four of six prior focused tails qualify.
The first individual-profile attempt stopped on a missing ISA diagnostic in
the H1 build, after a verified ordinary close. Its failure is retained. A new
fixed cohort with common diagnostic objects and unchanged arithmetic/winsys
members uses the separate `reval-block-v2` labels.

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
