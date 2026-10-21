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
artifacts were built manually. Results will be recorded separately from the
[previous cumulative series](hardware-cumulative-idle.md).
