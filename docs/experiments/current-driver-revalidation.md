# Current shared-driver revalidation

This follow-on starts from main `4a91aac97b89e93ce93457441856771dc745f9dc`.
It preserves the compiler/winsys implementation and tests explicit profiles.
The work does not tune MOSS, change inference precision, or run CI.
The initial sequence below remains the original declaration. The bounded
follow-on described under "Revised immediate verification" is a later scope
change; it does not turn an interrupted 30-minute test into a pass.

## Completed bounded revalidation

The fixed follow-on completed both submission soaks, two short lifecycle cases,
four corrected cache cases, two explicit precision cases, six LLM pairs,
15 cumulative-versus-combined pairs, and 15 replacement four-profile blocks.
The original application was restored and its native/gateway services are
verified ready and idle. All 119 executed-case ordinary-close receipts were
checked: 116 native execution passes (including three separately retained
technical-interruption arms) and three retained fixture failures. One of those
failures is the unpermitted block-12 owner whose GPU work never started. The
failed CPU-reference and compiler-profile cache-release gates remain failures;
statistical acceptance is reported separately from successful execution.
See the performance tables below for noninferior, regressed and inconclusive
metrics. No default activation, MOSS application optimization or CI was added.

## Predeclared sequence and acceptance

1. Verify the actual console owner and zero active/queued jobs; preserve the
   original SELF and normal close/restore procedure. Relink fresh minimal SELF
   artifacts against the current profile archives. Never overlap native titles.
2. Run bounded 1,800-second continuous two-producer submission for current
   cumulative and combined profiles. Require zero errors, uncertain completions
   and failed readbacks. This checks the new linked artifact; integer stress
   alone is not repeated H1/H3 compiler arithmetic qualification.
3. Repeat the actual half/synthetic-quantized matrix and half-encoding fixture
   for 1,800 seconds in one process. Recreate and destroy pipelines, shader
   modules, buffers, descriptors, pools, fences and queries only after completion.
   Require exact outputs throughout. Record per-cycle driver heap usage; growth
   exceeding 64 MiB after two warm cycles fails the bounded allocation-plateau
   gate. This is not a complete host-memory leak detector or lifetime guarantee.
   Without an independently available sensor, temperature is unmeasured.
4. Revisit generic latency tails using 101 warm observations per dispatch,
   copy and reference-GEMM condition, with identical warmups in both arms.
   Use 15 independent alternating AB/BA launch pairs, fixed before inspection;
   do not stop when significance first appears or pool the earlier five-pair
   series. Preserve raw samples and p95 values. Compare paired log ratios using
   a Student t interval (df=14), with a 5% non-inferiority boundary. Report both
   ordinary 95% intervals and simultaneous Bonferroni intervals for the six
   previously unresolved cumulative tails. An interval crossing the boundary
   remains inconclusive; a lower bound above it is a regression.
5. Inspect and test persistent-cache identity, serialization/restart and invalid
   identity rejection in isolated fixtures. Keep production cache activation
   disabled unless its distinct release identity is established. A common
   driver identity across different compiler profiles is a failed cache-release
   gate, even if a same-profile round trip succeeds.
6. Expand supported float-control and shader coverage and LLM contexts and
   quantizations where matching source, artifacts and bounded capacity exist.
   Keep unsupported features distinct from unexecuted cases. Preserve the 1%
   CPU-reference NRMSE limit and failed historical result; exact GPU A/B equality
   is a separate driver-delta gate. Record full CTS availability and actual run
   coverage explicitly, without using imported results as current evidence.
7. Restore the exact original SELF and ready/idle services, verify admission and
   ownership, and record any newly unloaded model state. Publish selected
   measurements and remaining limits; keep credentials, endpoints, raw captures,
   weights and native binaries private. GitHub Actions remains disabled.

## Status

### Pre-permit observation refusal in block 12

`reval-block-v2-12-b` received one successful ordinary launch request, but the
subsequent read-only owner observation refused because the ShellCore guard
returned `exact=0`. The original log does not identify which compared field
failed. No GPU permit or configuration was uploaded. The native title's
120-second permit wait expired with `native_owner_permit=0 GPU_calls=0`,
`FAIL GPU_skipped` and `END status=failed failures=1`; it produced no timing
samples. This is a retained admission failure, not an arithmetic regression.

A fresh read-only double snapshot matched the original boot and all eight
service identities. A fresh observation helper changed only its exclusive log
path, preserving all identity, artifact and registration guards and the original
launch receipt. It confirmed the same native owner, which was normally closed
once. The refusal and zero-GPU native failure remain in their original paths.

Before inspecting individual-profile effects, its unmeasured B slot is replaced
under `reval-block-v2r-12-b`. Block 12 keeps its three successful measured arms
and DACB order, with the technical delay recorded. Unlike the multi-hour gap in
block 9, this is a short pre-measurement interruption; no measured B value is
discarded. The primary cohort remains 15 blocks with unchanged warmups, batches
and thresholds. Offline results publish both block and case prefix overrides.

### Second transport interruption and block 9 replacement

During `reval-block-v2-09-d`, result polling lost host reachability. On
reconnection approximately 3 hours 44 minutes later, the boot identity, all
eight guarded service identities and the exact native owner were unchanged.
The complete native log extends the retained prefix and ends with
`END status=passed failures=0`. The first ordinary-close execution then
succeeded; there was no native test retry or console reboot. No cause of the
host observation gap has been established. A Windows event query returned no
matching sleep/wake/time-change events in that interval, which does not prove
that sleep was impossible.

Before inspecting individual-profile performance effects, block 9 is replaced
as a complete four-arm block under `reval-block-v2r-09-*`, in the same ABDC
order. The original three completed arms remain passed technical-interruption
evidence, excluded from the primary matched cohort; its fourth arm was never
started. Blocks 1–8 and 10–15 retain their original assignments. The primary
sample size remains 15 blocks, with unchanged warmups, timing batches and
acceptance thresholds. This exclusion follows an observation interruption,
not performance or numerical results. Both offline analyzers record the
explicit block-prefix override. No CI or automatic execution retries are used.

The read-only entry check found the expected original native/gateway owners,
zero queued/running jobs and no fault retention. Fresh current-profile minimal
artifacts were built manually. Results are separate from the
[previous cumulative series](hardware-cumulative-idle.md).

The fresh cumulative profile completed its 1,800-second continuous two-producer
test with 2,338,348 total submissions and 9,727,811,520 checked words. Both
producer summaries report zero errors and zero pending work; the final fixture
status and ordinary OS-close receipt pass. This is integer submission stress
after the initial compiler/arithmetic checks, not repeated compiler lifetime
qualification.

The first combined-profile control run was interrupted after its last durable
390.157-second heartbeat. A separate Qwen development session's ordinary
OS-close receipt matches the exact test process identity. The kernel record
also confirms ordinary queue suspension and completed title termination. This
run is **incomplete due to an external normal close**; it is neither a completed
soak nor evidence of a driver crash. Its logs and failed original close guard
are retained. A separate recovery record verifies that no native title remains
and the installed test SELF is unchanged. A new combined-profile case starts
from zero; the interrupted prefix is excluded from its duration and totals.
That fresh combined-profile control completed 1,800 seconds with 2,336,571
submissions and 9,720,358,208 checked words, zero errors and zero pending work.
The fixture's final status and ordinary-close receipt pass. Selected results
are recorded in [the current result record](current-driver-revalidation-results.json).
Public LLM fixture staging overlaps the resumed submission-stability phase;
these stress counters are not a matched throughput comparison. Only new model
data paths are written, without loading a model or changing the running SELF.
The latency-case admission guard requires this staging to finish before any
tail or four-profile block begins.

At the initial interruption, the repeated-compiler, expanded tail, isolated
cache, explicit float and expanded LLM cases were still unqualified; a
successful native build alone did not close those gates. Later measured
outcomes are recorded below. At that interruption, the original application
had not yet been restored. GitHub Actions and other CI remain unused.

A fresh local-ref audit also rechecks all 19 historical `experiment/ai-*`
branches against the [integration ledger](hardware-integration-ledger.json).
Every tip still matches its recorded inspected commit. Sixteen proposal
branches change only the driver README since the planning baseline; they have
no runtime driver patch to execute. The measurement branch and two historical
submission branches account for the other three. Keep these unimplemented
proposals separate from implemented profiles whose qualification is incomplete;
do not manufacture runtime measurements for a documentation-only plan.

The first repeated-compiler attempt exposed a fixture budget error: measured
quiet cycles near 3.3 seconds projected the 512-cycle ceiling to approximately
1,715 seconds, before the required 1,800 seconds. The operator stopped this
case through ordinary OS close, retained its prefix as incomplete and rebuilt
the fixture with a 4,096-cycle ceiling. The replacement starts from zero with
the same driver, duration, outputs and allocation-plateau thresholds. This
changes the test's maximum iteration budget, not driver code or acceptance.

## Control connection loss during the replacement lifetime case

The replacement completed 301 confirmed cycles, with the last completed-cycle
elapsed time of 1,012.473445274 seconds. Driver allocation stayed at 6,307,840
bytes across those completed cycles, and each completed-cycle record reports
zero retained objects. The next cycle had started when host log collection
timed out. The required 1,800 seconds and final native status are unproved.

The runner then issued its one guarded ordinary OS-close call. It returned
`0x80020003` with `request_accepted=0`; process absence and GPU cleanup were
not verified. Subsequent read-only attempts could reach neither process/log
services nor FTP. A non-consuming kernel snapshot attempt failed its transport
preflight, before executing the observer. These facts do not distinguish a
network/power interruption from an OS/GPU fault. The driver-fault cause remains
**undetermined**, and this case remains **unqualified**.

All subsequent GPU cases were prevented from starting, the read-only watcher
stopped, and both waiting host supervisors were retired. At that interruption, none of the expanded
tail, cache, explicit-float or LLM runs had executed in this follow-on. A host
audit of their 22 native builds and 473 distinct input hashes passed; that is
preparation evidence only. Both public LLM fixtures were transferred and fully
read back before the interruption, without inference.

The original application backup remains on the host. Its restoration and
service admission require a fresh check of boot identity and title ownership.
Keep the original failed close receipt and incomplete native prefix; do not
replay an old launch/close script or manufacture a successful close record.

## Owner-reported power-off and review of pre-reboot evidence

The owner subsequently reported that the console had ended operation and
powered off, rather than remaining frozen, and restarted it. Record this as
**an interrupted test with an owner-reported power-off**, not a proved driver
crash, accepted normal close or completed lifetime test. The reason for the
power-off is still undetermined.

The host retained the original pre-reboot native prefix, 17 identity-verified
temperature/resident-memory observations for this exact owner, the collection
traceback and the ordinary-close result. Review of those records found:

| Observation | Result | Limit |
| --- | --- | --- |
| Completed compiler/matrix cycles | 301; last completed elapsed time 1,012.473445274 seconds; no `FAIL` line in the retained prefix | The next cycle started; no final native result was captured |
| Driver allocation after completed cycles | Exactly 6,307,840 bytes throughout | This counter does not cover every OS, service or GPU allocation |
| Reported available direct-memory extent | Exactly 12,222,201,856 bytes throughout; query return code zero | Not a complete system-wide capacity or fragmentation proof |
| Native resident memory after the initial sample | 8,003-8,265 pages at 16,384 bytes/page, approximately 125.05-129.14 MiB; last sample 8,264 pages | The initial sample precedes warmup; virtual address-space size is not physical memory consumption |
| CPU temperature | 44-67 degrees C across 17 observations; last 63 degrees C | Sampled about once per minute; no power-supply or memory-junction sensor coverage |
| SoC sensor readings | Sensor 0: 41-52 degrees C, last 50; sensor 1: 41-61 degrees C, last 58 | Neither sensor is independently established as the GPU junction |
| Last 20 completed cycle durations | 3.312678398-3.335611829 seconds; median 3.3204552605 seconds | Describes the completed prefix, not the stalled or interrupted next cycle |
| Host response to lost log collection | One ordinary application-close call returned `0x80020003`, unaccepted | No console power-off request was issued; an error return does not establish the internal shutdown state |

The first captured failure is a response-read timeout while collecting the
native log. After that timeout, the close helper still verified the expected
boot, service identities, native owner and matching BigApp twice before its
single rejected close call. Therefore the evidence does not support claiming
that the entire console had already become unresponsive when log collection
first failed. Complete loss of management connectivity was observed later;
the exact power-off time is not measured.

The close helper's `getAppStatus` warning `0x80940004` also appears before three
successful closes in this series. That common warning alone does not identify
this incident's cause. The earlier Qwen close belongs to a different exact
native owner and remains evidence for that earlier interruption only.

These records show no growing driver-allocation counter, pre-stop arithmetic
error or progressive slowdown in the last completed cycles. They do **not**
exclude a later GPU/OS fault, an unobserved thermal/power event or an external
shutdown. No incident-time kernel snapshot was obtained before the power-off.
For context, 27 identity-verified observations during the completed combined
submission soak showed CPU readings of 65-72 degrees C, SoC sensor 0 at 53-61
and sensor 1 at 57-65. The interrupted case's sampled peaks are lower, but the
workloads differ and these sensors cannot rule out every thermal event.

After the owner restarted the console, all three management ports responded.
A read-only query proved a new boot after the interrupted native owner, found
zero native `eboot.bin` processes and verified the installed test SELF against
the last published hash. The former sandbox log returned HTTP 404. A new
non-consuming kernel-ring snapshot contained no matching previous native owner
or identified prior shutdown reason; it is post-reboot evidence and cannot
replace the missing incident-time ring. Historical PID absence and GPU cleanup
at the failed close remain unverified; the new boot is a separate recovery fact.
No GPU test, title launch, repeated close or code replacement was performed
during this review. At that review, the original application was still not restored.

Automatic rest-mode entry is a separate setting to check, supported by the
[official power-saving documentation](https://www.playstation.com/en-us/support/hardware/power-saving/).
The console's setting and inactivity history have not been collected. Rest
mode is not a confirmed explanation for the owner's reported power-off.

## Revised immediate verification

The owner questioned the need for another 30-minute run. Do not automatically
repeat the interrupted lifetime case or make its completion a prerequisite for
every remaining functional test. Preserve the original 1,800-second gate as
unqualified. The two completed continuous-submission soaks remain valid in
their separate scope.

After fresh boot/service/ownership admission, use a separately labeled
60-second pipeline-lifecycle case for the correctness-only control and the
cumulative profile, with unchanged numerical checks, proven fences and the
same allocation-growth threshold. Record the actual cycle count and duration;
this is bounded functional/resource regression coverage, not a substitute for
long-duration stability. Review each terminal result and normal-close receipt
before another case. Then proceed to isolated cache, float-mode and LLM
coverage; keep the predeclared independent-launch/sample counts for statistical
performance comparisons. Subsequent short-case execution is recorded below.

Future lifecycle diagnostics should retain phase boundaries and capture
non-consuming kernel/power-state observations to the host outside timed
latency windows. Missing pre-power-off evidence cannot be reconstructed by
reusing the previous boot's launch context. Keep the current admission block
until a newly observed session is bound into the launch helpers; do not merely
mark the failed ordinary-close receipt successful.

## Fresh runtime admission and short-case execution

A subsequent read-only discovery took two matching snapshots of the current
boot and relevant process identities. BigApp was idle and no native title was
present, but the readiness query reported the existing compatibility runtime
unloaded and no resident compatibility owner was found. The previous boot's
resident process cannot satisfy this boot's launch guards.

The original, unchanged compatibility loader and all 24 frozen input records
were verified on the host. Its restoration would reapply global temporary
kernel/ShellCore hooks, with reboot as the cleanup boundary. Automatic approval
review rejected the restoration before creating the host process because the
general verification authorization did not explicitly cover that global
runtime modification and its rollback risk. No restoration transfer, kernel
entry or native title launch occurred during that rejected attempt. The owner
then explicitly authorized the presented restoration. The same unchanged
runtime was applied once and reported ready; its new resident owner and a
successful readiness query were independently observed. No firmware or title
registration was changed. Fresh strict boot/service/session guards were bound
into the launch and ordinary-close helpers instead of removing those guards.

Unaffected host preparation completed: the new correctness-only control SELF
was manually built and all 49 provenance input hashes matched. Its 25 fixture
source files match the prepared cumulative fixture byte-for-byte. The two
archives remain the pinned control and cumulative archives; only their profile
and permitted build/log identities differ.

The first control-case preflight refused to launch because the reboot had
removed the existing title's nullfs mapping. Its terminal controller record
reports `launch_calls=0` and `GPU_calls=0`; it is a refused preflight, not a
failed native driver execution. The preserved mapping target was an empty
project-owned directory. One bounded mount-only helper verified the actual
boot/services, registered metadata, source hashes, mount link and empty target,
then restored only that existing title mapping with its original `flags=0`.
The `system_ex` filesystem stayed read-only; there was no registration update,
directory creation, unmount or native launch. All mapped file hashes and
inodes were checked before admitting a newly labeled control case. The original
mapping itself did not have the read-only flag; do not describe it as a
read-only nullfs mapping.

| Short lifecycle case | Completed cycles | Actual elapsed seconds | Errors / pending | Driver allocation bytes | Ordinary close |
| --- | --- | --- | --- | --- | --- |
| Correctness-only control | 14 | 62.052222925 | 0 / 0 | 6,307,840 throughout | Accepted; native owner absent |
| Cumulative | 16 | 62.901110841 | 0 / 0 | 6,307,840 throughout | Accepted; native owner absent |

Both requested 60 seconds and finished the current cycle before reporting a
native pass. These are one-process-per-arm functional/resource observations.
Cycle counts are not a statistically qualified speedup, and they do not close
the original 1,800-second lifetime gate. The same exact arithmetic checks and
allocation-growth threshold were retained. No MOSS inference was run.

All three fixed LLM model files were subsequently read back in full after the
reboot and matched their previously declared hashes. This verifies input
identity; it is not inference execution or a model-quality result.

## Empty-cache oracle correction

The first control cold-cache case created 28 pipelines with valid feedback,
serialized a 252,392-byte application cache, and passed every matrix/numeric
readback. Its invalid-UUID branch returned a 36-byte empty serialization. The
fixture incorrectly compared that total size with the 32-byte standard header
length and reported one failure. Preserve this native failure and its ordinary
close receipt; do not relabel it as a pass or a proved driver regression.

The replacement oracle creates an independent empty `VkPipelineCache` and
compares the incompatible-UUID cache's entire serialized contents against it.
This retains the intended requirement that no incompatible payload survives,
without assuming driver-private empty-serialization overhead is zero. Both
profiles are rebuilt with the same correction and new isolated `v2` namespaces;
the original namespace and failed prefix remain untouched. Replacement cases
use suffix `a02`; `analyze_cache.py --case-suffix a02` keeps those results
separate. No driver code or numerical threshold changed.

All four replacement cache cases passed and were ordinarily closed. Both
profiles had 0/28 application-cache hits cold and 28/28 after restart. Each
restart imported the exact saved cache; incompatible-UUID serialization matched
the independently created empty cache in full. However, the two compiler
profiles returned the **same UUID**. Same-profile reuse therefore passes while
the compiler-profile cache-release gate **fails**. Production persistent caches
remain disabled; these one-process-per-phase cases do not qualify a statistical
cache speedup. A future cache-identity correction needs its own driver change
and isolated evidence before production activation.

Host source inspection provides a consistent explanation for this release-gate
failure. At the pinned Mesa source, `radv_device_get_cache_uuid` hashes
`RADV_BUILD_ID_OVERRIDE` when that definition exists. Both build manifests retain
the same Mesa commit as that override, and the profile builder replaces shader
and winsys objects without rebuilding the physical-device object that produces
the UUID. This is not proof that an incompatible shader was actually reused:
the native cases imported only their own profile's cache. It is a reason to
retain the stricter profile-isolation gate.

A separate follow-up should derive a reproducible release identity from the
Mesa pin, downstream code/patch identity, explicit compiler profile, and relevant
build/ABI options, then rebuild the object that emits the identity. Do not use
a build timestamp or a model name. Verify stable identities for repeated equal
builds and distinct identities for compiler-different builds, including the
reported pipeline-cache and shader-binary identities. Retest actual cross-profile
cache imports and corrupt/truncated inputs in new isolated namespaces, with
exact arithmetic readbacks and cold/restart feedback. Keep production caches
disabled until those checks pass. This specification does not change the
archives used by the current fixed performance cohorts.

During the functional group, a bounded read-only observer retains complete
131,072-byte kernel-ring snapshots on the host, using the supported `sysctl`
query format. An initial unsupported `-b` query returned a diagnostic rather
than ring data; those two responses are retained as unusable observations.
The corrected observer verifies contiguous offsets and the full ring length
before accepting a snapshot. Stop it before the independent latency series;
functional-group timings are exploratory and include observer activity.

## Explicit float-control and expanded LLM results

The explicit precision pair passed and both native owners were ordinarily
closed. Eight explicit SPIR-V variants across actual Wave32 and Wave64 covered
9,437,184 scalar results per profile. Every raw bit matched; numeric,
classification and NaN-payload differences were zero. Strict CPU reference
checks passed for 2,097,152 scalars per profile. Other tested FTZ/RTZ variants
establish GPU A/B equality within this fixture, not full float-mode conformance
or all possible operand pairs. The complete-vector SHA-256 is
`1ccc29bb94655ec4a7c1c8158841d6ec9696ad58ff4000f65964fede75b8bc4b`.

The LLM cohort currently has 6/6 completed comparison pairs. Each
case uses three GPU rounds (one warmup and two warm observations), one
teacher-forced CPU round, complete saved logits, exact fixed model hashes and
token streams, and persistent caching disabled before backend initialization.
All completed native cases passed their execution checks and ordinary close;
the separate CPU quality gate is retained below without relaxing its limits.
The 128-token context uses 64 prefill and 32 decode tokens; the 2048-token
context uses 1920 prefill and 128 decode tokens. Every measured matrix node is
GPU-placed, with zero CPU or unknown matrix nodes. This is fixed-token numerical
qualification, not a natural-language task-quality evaluation.

| Model / context capacity | GPU scalars compared | GPU A/B | CPU-reference NRMSE, both profiles | Full CPU-reference gate |
| --- | --- | --- | --- | --- |
| stories15M Q4_0 / 128 | 3,168,000 | Exact | 1.159915% | **Fail** |
| stories15M Q4_0 / 2048 | 12,384,000 | Exact | 1.449804% | **Fail** |
| TinyLlama 1.1B Q4_K_M / 128 | 3,168,000 | Exact | 1.615349% | **Fail** |
| TinyLlama 1.1B Q8_0 / 128 | 3,168,000 | Exact | 0.785940% | Pass |
| TinyLlama 1.1B Q4_K_M / 2048 | 12,384,000 | Exact | 2.620051% | **Fail** |
| TinyLlama 1.1B Q8_0 / 2048 | 12,384,000 | Exact | 1.296558% | **Fail** |

The full CPU gate requires maximum absolute error <=0.5, NRMSE <=1%, and cosine
similarity >=0.999. Equal GPU outputs establish no arithmetic change between
these two driver profiles within the tested cases; common CPU-reference failures
remain failures. Production-wide model quality is unproved.

| Model / context capacity | Prefill tokens/s, control / cumulative | Decode tokens/s, control / cumulative |
| --- | --- | --- |
| stories15M Q4_0 / 128 | 13198.015 / 12742.672 | 1537.971 / 1520.106 |
| stories15M Q4_0 / 2048 | 51189.714 / 52052.865 | 1331.808 / 1330.243 |
| TinyLlama 1.1B Q4_K_M / 128 | 1653.114 / 1722.953 | 299.183 / 298.582 |
| TinyLlama 1.1B Q8_0 / 128 | 1705.285 / 1737.033 | 231.473 / 231.503 |
| TinyLlama 1.1B Q4_K_M / 2048 | 2803.199 / 2890.289 | 255.760 / 256.343 |
| TinyLlama 1.1B Q8_0 / 2048 | 2990.134 / 3004.839 | 208.437 / 207.720 |

These throughput observations come from one independent process and two warm
observations per profile. The read-only functional observer was active. Do not
claim a statistically qualified speedup or regression from these values.
Native case artifacts, exact vector/log hashes and reference metrics are
selected in the accompanying JSON; raw logits, models and owner details remain
private. No MOSS generation was requested.

## Full CTS availability

A read-only authenticated GitHub metadata request for the previously referenced
`mihawk-99/PS5_VK-GL-CTS` returned HTTP 404 again on 2026-10-21. This establishes
that the repository is not accessible to this account, not that the project
does not exist or that CTS is unsupported by the hardware. No new native CTS
run was made. These bounded compute fixtures do not substitute for full Vulkan
conformance, and historical upstream results do not qualify these archives.

## Completed cumulative-versus-combined follow-up

All 15 alternating launch pairs completed exact arithmetic, copies, timeouts,
fragmentation, concurrent submission and ordinary OS close. Each condition
retains 101 warm observations. The functional kernel observer had stopped;
there was no model transfer or inference during the timed cohort. Compare
cumulative H1/H3 plus idle completion against the combined H1/H3 control.

The completed-fence hot-query equivalent median across launch medians changed
from 350.306 ns to
31.585 ns. The paired geometric
time change is -90.953115%, with the
all-42-metric simultaneous 95% interval
[-91.047840%,
-90.857387%]. This measures a repeated
completed-fence query, not whole inference speed.

Across the 42-metric simultaneous family, 35 metrics establish no more than
5% time increase, seven remain inconclusive, and none establishes a regression
above 5%. In the separately declared six-metric follow-up family, four qualify
and two remain inconclusive. Keep those two open rather than treating absence
of a proved regression as universal non-regression.

| Predeclared metric | Paired time change | Six-metric simultaneous 95% interval | Within 5% gate |
| --- | --- | --- | --- |
| `dispatch.0.wall_ns.p95` | -1.632% | [-9.193%, +6.559%] | Inconclusive |
| `dispatch.1.wall_ns.p95` | -0.653% | [-3.621%, +2.407%] | Noninferior |
| `copies.16.gpu_ns.p95` | -0.024% | [-0.154%, +0.105%] | Noninferior |
| `reference_gemm.0.wall_ns.p95` | -9.376% | [-20.938%, +3.876%] | Noninferior |
| `reference_gemm.0.gpu_ns.p95` | -9.803% | [-22.993%, +5.645%] | Inconclusive |
| `reference_gemm.2.wall_ns.p95` | -1.113% | [-1.864%, -0.356%] | Noninferior |

Full paired values, orders, intervals and input-log digests are in
[the performance record](current-driver-revalidation-performance.json).
The independent H1/H3/cumulative block cohort follows with its original fixed
sample count. Default activation, the failed CPU-reference gates and the failed
compiler-profile cache-release gate remain unchanged.

## Individual-profile diagnostic admission correction

The first four-profile attempt passed its correctness-only case, then stopped
on `reval-block-01-b`. That H1 case passed all 321 dispatch readbacks and 107
completed-fence rounds, but reported `END status=failed failures=1` while
retrieving the first matrix pipeline's executable representation. Only text
representations were available; the fixture required the diagnostic binary
`AMD machine code` representation. No matrix timing sample, copy phase or
concurrent-submission phase ran in that failed case. Its ordinary OS close was
accepted and native owner absence verified. Preserve this native failure.

The selected H1 and H3 archives both had `capture_isa=false`. Earlier artifact
readiness verified hashes but missed this required diagnostic capability. This
is a test-build admission error, not demonstrated arithmetic corruption or a
proved H1 driver regression. The builder now rejects a missing, uncaptured or
hash-mismatched profile manifest before creating output. A manual negative
check rejected the old H1 archive before compilation or console access.

New H1/H3 archives add exactly the known diagnostic `radv_pipeline.c.o` from the
captured correctness-only control. Each retains the other 703 of 704 archive
members byte-for-byte, including shader compilation and winsys behavior. The
cumulative archive uses that exact diagnostic object too; its diagnostic source
already matched the control, and its other 703 members also remain unchanged.
All four profiles now share diagnostic object SHA-256
`77ade623f847e1af5f2697c99188f8a7efcd2772468e50c3470ad4adc4fee1de`.
The four relinked fixtures have identical sets of 25 source files and 50 verified
provenance entries each. No optimization, arithmetic, synchronization, warmup,
sample count or acceptance threshold was changed.

The two original cases remain separate and are excluded from the new fixed
15-block cohort. New labels start with `reval-block-v2`; both block analyzers
receive that explicit prefix. The replacement cohort starts at block one with
the same declared ABDC/BCAD/CDBA/DACB orders, 101 generic warm observations,
five 256-dispatch matrix batches and 15 paired block observations. Restarting
for this identified diagnostic error is not a performance-based optional stop.
The completed 15-pair cumulative-versus-combined result remains unchanged.
The first replacement H1 case passed: all 14 actual machine-code captures,
176 matrix observations and 16 additional half-encoding checks were retained,
and ordinary close succeeded. This confirms the diagnostic recovery, not the
completion or statistical acceptance of all 15 new blocks.

## Pre-close transfer timeout in the replacement cohort

`reval-block-v2-03-c` completed every native check with a passed final result.
The host then timed out while reading back the newly staged ordinary-close
helper, before writing an execution intent or issuing its close request. The
cohort stopped. A read-only inspection found the expected native PID and
verified the complete staged helper byte-for-byte. The already staged helper
then executed for the first time, retained all exact boot/service/owner guards,
issued one ordinary close, and verified native owner absence. There was no
GPU-test rerun, helper restaging, close-request retransmission, force kill or
manual GPU-resource release.

The nine completed replacement-cohort cases remain in their original blocks.
Only the 51 not-yet-started cases resume, with the same artifacts, orders,
sample counts and statistical rules. Preserve the original host transport error
alongside its separate recovery receipt; it is not a native arithmetic failure
or a reason to delete a timing observation.

## Zero-launch service guard refusal

The first launch preflight for `reval-block-v2-05-a` refused at the ShellCore
service check with `launch_calls=0` and `GPU_calls=0`. The exact mismatching
field was not logged, so its cause remains unknown. A later independent
read-only double snapshot matched the original boot and all eight pinned
service identities, including ShellCore PID, parent, UID, process start time,
name, normal process state and no tracer. The compatibility readiness query
was loaded, BigApp was idle and no native title was present. Do not describe
this as a confirmed ShellCore restart or disable its guard.

A fresh one-use helper retained every original identity condition. Its new
nonce and output path were the only admission changes; the refused helper and
its original log remain untouched. The still-unexecuted fixed slot then ran
once, passed all native checks and was ordinarily closed. Its successful
launch log is separate from the refused log, in the same case's startup
folder. The 17 completed cases remain in the cohort and only the remaining
43 cases resume. No numerical sample, block order or acceptance rule changed.

## Fixed-cohort latency and matrix results

All 30 cumulative-versus-combined launches and all 60 four-profile block
launches completed their native functional checks and ordinary OS close.
The functional observer was stopped before these measurements. The original
five-pair observations are not pooled into these fixed 15-pair cohorts.
All selected complete blocks are retained; no optional stopping or effect-based
outlier deletion was used. The technically interrupted original block 9 has
three passed arms retained separately; its complete four-arm replacement was
declared before inspecting individual-profile effects. In block 12, the original
B title timed out without a GPU permit after an owner-observation guard refusal;
it has no GPU timing samples. Its failed log and ordinary-close receipt are
retained. A fresh B measurement was declared under `reval-block-v2r-12-b`,
preserving the other three measured arms and DACB order. The technical delay
is retained in the launch history, without an effect-based exclusion or changed
acceptance boundary. Full estimates, paired
launch values, confidence intervals, orders,
and input-log digests are in
[the performance record](current-driver-revalidation-performance.json).

| Contrast | Noninferior generic metrics, all-42 simultaneous family | Regressions above 5%, same family | Unresolved prior follow-up metrics, focused family |
| --- | --- | --- | --- |
| Cumulative vs combined | 35/42 | 0 | 2/6 |
| fma vs correctness-only | 33/42 | 0 | 8/13 |
| licm vs correctness-only | 33/42 | 0 | 1/7 |
| cumulative vs correctness-only | 33/42 | 0 | 3/6 |

Noninferior means the simultaneous interval's upper bound is <=5% time
increase. Regression means its lower bound is >5%. Other metrics remain
inconclusive. Focused families use the unchanged historical 6/13/7 sets;
all-42 intervals apply separately within each contrast. They are not a joint
guarantee over three contrasts or over every Vulkan workload.

The predeclared 256x256/local-64 half-input/F32-accumulation matrix example is
reported below for both actual wave sizes. Negative values mean lower GPU
time. Each launch uses five warm 256-dispatch batches per condition; estimates
use 15 paired launch medians. The simultaneous family contains all 24 matrix
conditions within the contrast, separate from the generic family.

| Profile vs correctness-only | Wave | GPU-time change | Simultaneous 24-metric 95% interval |
| --- | --- | --- | --- |
| fma | 32 | -12.824% | [-13.927%, -11.708%] |
| fma | 64 | -14.254% | [-14.873%, -13.630%] |
| licm | 32 | -8.002% | [-9.016%, -6.977%] |
| licm | 64 | -12.743% | [-13.442%, -12.038%] |
| cumulative | 32 | -19.182% | [-20.281%, -18.068%] |
| cumulative | 64 | -24.056% | [-24.648%, -23.460%] |

H3 and cumulative meet the 5% noninferiority boundary in all 24 matrix
conditions; H1 meets it in 23. Its remaining 128x128/local-64/Wave32
half-input/F32-accumulation condition has a -1.786% paired time estimate and
a simultaneous interval of [-9.292%, +6.340%], so it remains inconclusive.
No matrix contrast establishes a regression above 5%. Generic metrics still
have nine inconclusive all-42 intervals in each profile/control contrast;
neither successful execution nor a faster reference matrix resolves them.

Exact matrix and additional half-encoding readbacks passed. Captured machine
code/resources were stable within each profile across its 15 launches, and
actual wave sizes matched the requests. Synthetic fixed-scale nibble matrices
are distinct from production GGML quantization. Default profile activation and
the persistent-cache policy were not changed by this measurement cohort.

## Additional read-only observation

During the first cumulative soak, the public ABI references in
[ps5-hwinfo](https://github.com/drakmor/ps5-hwinfo/blob/main/main.c) identified
optional CPU/SoC temperature and clock queries. A separate bounded observer
uses those read APIs without changing identity, clocks, fan policy or GPU state.
The first successful snapshot was obtained late in that first soak, so earlier
temperatures cannot be reconstructed. Subsequent long tests are sampled about
once per minute; the observer skips the tail series to avoid adding work inside
latency comparisons. SoC sensor IDs are retained without assuming which is a
GPU temperature. Raw clock-domain labels remain independently unverified.

The observer also reads native-process resident pages through `KERN_PROC_PID`.
It accepts a sample only when the public SDK structure size, PID and process
start time match the verified native owner. This adds a bounded CPU resident
memory-growth observation alongside the fixture's driver-allocation counts;
neither metric alone proves the absence of every host/GPU memory leak.

Host and console wall clocks are not synchronized: the resumed test's owner
start time is approximately 12 minutes ahead of its host observation. Durations
and soak acceptance use the fixture's `CLOCK_MONOTONIC`, not differences between
host and console wall-clock timestamps. Cross-session termination attribution
uses exact PID, process start identity and application ID together with the
ordinary-close receipt; timestamp proximity alone is insufficient.

## Selectable individual profiles

The current main also exposes individual H1 and H3 profiles. Their historical
13 and 7 unresolved generic metrics are retained in the source-integration
record. Revisit these with a separate 15-block series, rather than attributing
the cumulative profile's result to every option. Each block runs the current
correctness-only control, H1, H3 and cumulative profiles once, with 101 warm
observations per condition. Use the fixed repeating balanced orders ABDC,
BCAD, CDBA, DACB (A=control, B=H1, C=H3, D=cumulative). Pair each candidate
with that block's control; preserve the actual order in the result record.
The historical unresolved metric sets define the 13/7 follow-up families;
also report simultaneous intervals over all 42 generic metrics per comparison.
These new logs are separate from the cumulative-versus-combined 15-pair series.
`analyze_profile_blocks.py` retains both the full block order and the actual
control/candidate order for each contrast. Its 42-metric simultaneous interval
applies within that contrast; it is not a simultaneous guarantee across all
three contrasts.

The same completed blocks retain the unchanged 24 matrix timing conditions:
half-input/F32-accumulation and synthetic-nibble matrices, three workgroup sizes,
both actual wave sizes, and dimensions 128/256. Each launch retains five warm
256-dispatch batches per condition. Analyze all 24 using the 15 paired launch
medians, df=14, reporting ordinary and 24-metric Bonferroni intervals. Verify
stable captured ISA/resources within each arm with the existing decoder before
comparison. This secondary family is declared before those blocks execute; it
does not provide joint coverage over 66 generic/matrix metrics or all three
profile contrasts. The previously reported 256/local-64 half-input condition
remains the reference example rather than selecting the largest new gain.

## Original service restoration after this series

The exact saved 107,911,351-byte SELF was restored and read back in full:
`2da5c0851cdebe83225edc054f3daf7e4aecd408d3893a9171eb4ad43a22d92d`.
Actual native/gateway owners match their startup receipts. Both services are
ready with zero running/queued jobs and no fault retention. Original startup
admission passed all 14 baseline gates, 16 fusion readbacks and 20 additional
kernel readbacks, with zero reported mismatches or nonfinite values.

The first startup-log reader refused at its boot guard before copying any
bytes because its template still pinned the previous boot. That failed
zero-copy receipt is retained. A fresh reader bound to the current verified
boot and all eight service identities passed the same three-phase owner/file
guards and restored directory metadata. The original native process was not
restarted, no GPU resource operation was requested by the reader, and no
configuration or credential was read. The gateway was then started once.
All 119 executed native-case close receipts were checked independently;
all local GPU test supervisors have stopped.

The native health record reports `model_loaded=false`
and `gpu_verified=false` after restoration.
Weights are not loaded; the next generation will load them. The
restoration did not request an image generation, change model/settings files,
adopt a candidate archive or enable persistent caching. The original service
mode and unlimited-generation configuration were preserved.

Native execution completion does not close the original interrupted
1,800-second repeated-lifetime gate, unavailable full CTS, common failed LLM
CPU-reference cases, or remaining statistical uncertainties. The earlier
owner-reported power-off still has an undetermined cause. New GPU experiments
require fresh admission of this now-running original service rather than
reusing a closed test title's launch context. GitHub Actions remains disabled,
with zero workflow runs and no webhooks at the final publication checks.
