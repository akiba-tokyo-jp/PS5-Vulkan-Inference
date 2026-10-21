# Current shared-driver revalidation

This follow-on starts from main `4a91aac97b89e93ce93457441856771dc745f9dc`.
It preserves the compiler/winsys implementation and tests explicit profiles.
The work does not tune MOSS, change inference precision, or run CI.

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

The remaining repeated-compiler, expanded tail, isolated cache, explicit float
mode and expanded LLM cases are not qualified merely because their native
artifacts build successfully. Their measured outcomes must be recorded before
closing those gates. The original application has not been restored after this
interrupted series. GitHub Actions and other CI remain unused.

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
stopped, and both waiting host supervisors were retired. None of the expanded
tail, cache, explicit-float or LLM runs has executed in this follow-on. A host
audit of their 22 native builds and 473 distinct input hashes passed; that is
preparation evidence only. Both public LLM fixtures were transferred and fully
read back before the interruption, without inference.

The original application backup remains on the host. Its restoration and
service admission require restored control connectivity and a fresh check of
boot identity, title ownership and ordinary OS cleanup. The last published
test SELF cannot be treated as a verified current runtime after the outage.
Keep the original failed close receipt and incomplete native prefix; do not
replay an old launch/close script or manufacture a successful close record.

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

The same upcoming blocks also retain the unchanged 24 matrix timing conditions:
half-input/F32-accumulation and synthetic-nibble matrices, three workgroup sizes,
both actual wave sizes, and dimensions 128/256. Each launch retains five warm
256-dispatch batches per condition. Analyze all 24 using the 15 paired launch
medians, df=14, reporting ordinary and 24-metric Bonferroni intervals. Verify
stable captured ISA/resources within each arm with the existing decoder before
comparison. This secondary family is declared before those blocks execute; it
does not provide joint coverage over 66 generic/matrix metrics or all three
profile contrasts. The previously reported 256/local-64 half-input condition
remains the reference example rather than selecting the largest new gain.
