# Driver development: complete offline coverage of the 51-candidate audit

All 51 audited candidates have an explicit implementation or source-backed
disposition. Feasible source changes are split into verification branches and
combined on `review-next/combined-offline-driver`. Main receives only the owner
policy change removing delegation restrictions; new runtime candidates are not
default releases. Exact source revisions and output identities are recorded per
recipe below; later documentation/checker commits do not change the runtime patches.

PS5 connections, health queries, native execution, deployment, application relinks
and CI were all zero. Persistent caches remain disabled. No native speedup is
claimed. Existing MOSS/LLM measurements remain historical controls; this task did
not rerun them or change an active executable.

The [machine-readable coverage ledger](driver-development-offline-coverage-20261023.json)
maps every original ID, branch, commit, patch, actual checks and remaining gate.
Twenty-four candidate IDs include runtime source changes; Q06 and narrow M02
share one implementation, so this is not a count of independent patches. Build
guards/provenance, patch lifecycle and standalone corpora add separate tooling.
Existing working mechanisms were retained where no missing optimization was
demonstrated. Missing public contracts and client-owned alternatives were not
misrepresented as implemented ports.

## Combined build

All three recipes cross-compiled their complete selected dependency closure on
PC in two stages, with eight affected translation units per stage. Each archive
preserved all 704 member occurrences, including 696 untouched occurrences. The
actual generic adapters passed ABI 3, ELF64 x86-64, strong-symbol and source/object
checks. Each second stage passed exact semantic cache binding, allowing only the
generated UUID insertion. No preserved application-native adapter is thereby
qualified. See [recipes and integration gates](offline-development-integration.md).

`offline-integrated-control` is a compiler comparison control **inside the new
runtime candidate**, not the pristine upstream runtime. Vector/H3 retains the
historical general H3; vector/bounded replaces H3 with bounded LICM. The historical
idle completion mechanism is preserved in all three.

| Recipe | Build source revision | Two-stage / ABI 3 / semantic identity |
| --- | --- | --- |
| `offline-integrated-control` | `675c828` | Passed |
| `offline-integrated-vector-h3` | `0b98b38` | Passed |
| `offline-integrated-vector-bounded` | `f911b07` | Passed |

- `offline-integrated-control`: final archive SHA-256 `e0c0273c4bbd59584628d9cf1d7ede42a675c9d25ce6da54961097bfe60271d2`; cache input identity `7cbfe38ee795b72402a705d27e837be9cc5939c47d6cb4a05ca237d40409e376`.
- `offline-integrated-vector-h3`: final archive SHA-256 `8db7bcc8db256e145cc0adb0005c15e37c4f0d6fe97e810e7db826ffc7295040`; cache input identity `5a663afc4eb57aea4d7dac9acb2ce9a00e4f35d0c170ac4fbc923831796492ab`.
- `offline-integrated-vector-bounded`: final archive SHA-256 `5d4ed424f3167815b97b2d53ed94a61d13340695dae084477af31df8a5be9812`; cache input identity `a4d8ba1c25c11eb9f3a4bb3b01691ec330c1ba33ebc4f99aaeb2a3ce7ade3841`.

The first bounded-recipe preparation stopped before compilation because a
captured patch path reached Windows Git's 260-character limit. The identical
read-only patch check succeeded with long-path handling. A fresh short output
path completed both stages; failed private staging was retained. Use a short
fresh output path for nested atomic preparation on Windows.

## Completed PC checks

All **19 composed-source CPU check groups passed** on the exact vector/H3
second-stage overlay. This includes actual extracted driver functions, real
host conditions/threads and controlled service stubs; it is not GPU execution.
The [composed-source report](combined-source-cpu-checks-20261023.md) records the
source tree and each outcome. Selected evidence:

| Area | PC evidence |
| --- | --- |
| Wait batching | Busy two-pass case: 32 marker samples to 2; host-ready case: 15 to 0 |
| Submission planning | 50,000 planner/reference cases plus 7 boundary/failure cases |
| Command storage | 10,000 warm cycles with zero extra heap allocation; 25 capacity/lifecycle cases |
| Internal submit storage | 50,000 ownership cases and 10,000 warm dedicated cycles with zero extra Direct allocation; overlapping waits 3 to 1 |
| Sequence lifetime | 500,000 marker-reference and 500,000 admission cases, plus 10 explicit edge cases |
| Shared fault | 80,000 calls across 8 real CPU threads; one first-fault notification |
| Allocator search | 512,357 oracle operations; sampled bitmap probes 46,317,800 to 1,337,239 |
| Cleanup and ownership | 32 cleanup scenarios plus 4 retry checks; 19 mapping/ownership cases |
| Contracts and errors | ABI 3: 15 cases; clock helper: 8 cases; initialization: 50 cases across four modes |

Probe counts and avoided allocations are work-reduction observations, not
measured console elapsed-time improvements. Categories within an individual
checker can overlap and must not be summed as independent cases. The 71 utility
tests passed normally and under `python -O`. Compiler-specific NIR/ACO/encoding
results, strict numerical references and alternative limitations remain in each
candidate's report.

## Candidate map

| ID | Completed offline outcome | Independent branch |
| --- | --- | --- |
| [A01](a01-dependency-build.md) | implemented offline checked | `experiment/a01-dependency-build`, `fix/a01-fresh-compiler-dependencies`, `fix/a01-a03-control-input-drift` |
| [A02](a02-build-guards.md) | implemented offline checked | `experiment/a02-build-guards` |
| [A03](a03-build-provenance.md) | implemented offline checked | `experiment/a03-build-provenance`, `fix/a01-fresh-compiler-dependencies`, `fix/a01-a03-control-input-drift` |
| [A04](a04-platform-contract.md) | Implemented source; PC checked | `experiment/a04-platform-contract`, `experiment/a04-checked-cleanup-contract`, `fix/a04-strong-adapter-symbols` |
| [A05](a05-explicit-capabilities.md) | Implemented source; PC checked | `experiment/a05-explicit-capabilities` |
| [A06](a06-patch-lifecycle.md) | implemented registry complete and profiles validated | `experiment/a06-patch-lifecycle` |
| [Q01](q01-monotonic-waits.md) | Implemented source; PC checked | `experiment/q01-monotonic-waits` |
| [Q02](q02-batched-completion-scan.md) | Implemented source; PC checked | `experiment/q02-batched-completion-scan` |
| [Q03](q03-deadline-backoff.md) | Implemented source; PC checked | `experiment/q03-deadline-backoff` |
| [Q04](q04-immutable-submission-plans.md) | Implemented source; PC checked | `review-next/q04-immutable-submission-plans` |
| [Q05](q05-command-chunk-reuse.md) | Implemented source; PC checked | `review-next/q05-command-chunk-reuse`, `fix/q05-reuse-capacity-bound` |
| [Q06](q06-submission-memory-reuse.md) | Implemented source; PC checked | `review-next/q06-submission-memory-reuse` |
| [Q07](q07-platform-initialization.md) | Implemented source; PC checked | `experiment/q07-platform-initialization` |
| [Q08](q08-shared-queue-faults.md) | Implemented source; PC checked | `experiment/q08-shared-queue-faults` |
| [Q09](q09-transactional-state.md) | Implemented source; PC checked | `experiment/q09-transactional-state` |
| [Q10](q10-timeline-reuse.md) | existing point reuse retained no runtime replacement justified | `review-next/q10-existing-timeline-reuse-validation` |
| [Q11](q11-public-async-contract.md) | blocked public async contract inventoried | `review-next/q11-public-async-contract` |
| [Q12](q12-sequence-lifetime-proof.md) | Implemented source; PC checked | `review-next/q12-sequence-lifetime-proof`, `fix/q12-idle-composition` |
| [M01](m01-granule-word-search.md) | Implemented source; PC checked | `review-next/m01-faster-virtual-range-allocator` |
| [M02](m02-internal-direct-reuse.md) | Implemented source; PC checked | `review-next/m02-internal-direct-reuse-contract`, `review-next/q06-submission-memory-reuse` |
| [M03](m03-bo-wait-disposition.md) | source audit retain existing global wait | `review-next/m03-per-bo-completion-disposition` |
| [M04](m04-transactional-cleanup.md) | Implemented source; PC checked | `review-next/m04-transactional-unmap-free-and-quarantine`, `review-next/m04-construction-rollback-checks` |
| [M05](m05-checked-sizes.md) | Implemented source; PC checked | `review-next/m05-checked-sizes-alignments-and-submission-count` |
| [M06](m06-single-pool-budget.md) | Implemented source; PC checked | `review-next/m06-unified-pool-heap-budget-accounting` |
| [M07](m07-sparse-binding-disposition.md) | existing buffer coalescing credited additional coalescing conditional | `review-next/m07-sparse-coalescing-disposition` |
| [M08](m08-mapping-ownership.md) | Implemented source; PC checked | `review-next/m08-imported-and-placed-mapping-ownership` |
| [T01](t01-copy-routing-audit.md) | source route audit thresholds unchanged | `review-next/t01-copy-fill-routing-audit` |
| [T02](t02-visibility-contract-audit.md) | source visibility matrix conservative actions retained | `review-next/t02-visibility-contract-audit` |
| [T03](t03-zero-initialization-audit.md) | source required zero audit control retained | `review-next/t03-required-zero-initialization-audit` |
| [T04](t04-barrier-semantics-audit.md) | source barrier attribution no action removed | `review-next/t04-barrier-semantic-attribution-audit` |
| [C01](c01-vector-half-select.md) | Implemented source; PC checked | `experiment/c01-vector-half-select` |
| [C02](c02-bounded-late-licm.md) | Implemented source; PC checked | `experiment/c02-bounded-late-licm` |
| [C03](c03-aco-resource-corpus.md) | existing occupancy aware scheduler retained no override justified | `experiment/c03-aco-resource-corpus` |
| [C04](c04-per-shader-policy.md) | existing per shader policy retained no override justified | `experiment/c04-per-shader-policy-checks` |
| [C05](c05-vector-memory-corpus.md) | existing vectorization retained no missing rule demonstrated | `experiment/c05-vector-memory-corpus` |
| [C06](c06-quantized-unpack-corpus.md) | existing unpack lowering retained no new rule justified | `experiment/c06-quantized-unpack-corpus` |
| [C07](c07-uniform-memory-corpus.md) | existing uniformity and memory proof retained | `experiment/c07-uniform-memory-corpus` |
| [C08](c08-subgroup-lane-corpus.md) | existing subgroup lowering retained no lds rewrite justified | `experiment/c08-subgroup-lane-corpus` |
| [C09](c09-scratch-pressure-corpus.md) | spill resource instrumentation implemented allocator retained | `experiment/c09-scratch-pressure-corpus` |
| [C10](c10-profile-cache-identity.md) | Implemented source; PC checked | `experiment/c10-profile-cache-identity`, `fix/c10-second-stage-identity-gate`, `fix/c10-semantic-second-stage-binding` |
| [C11](c11-disabled-persistence-guard.md) | Implemented source; PC checked | `experiment/c11-disabled-persistence-guard` |
| [C12](c12-host-opcode-matrix.md) | host research implemented capabilities unchanged | `experiment/c12-host-opcode-matrix` |
| [V01](v01-opt-in-telemetry.md) | Implemented source; PC checked | `experiment/v01-opt-in-telemetry`, `fix/v01-checked-count-composition`, `fix/v01-planner-composition` |
| [V02](v02-clock-lifetime-errors.md) | Implemented source; PC checked | `experiment/v02-clock-lifetime-errors` |
| [V03](v03-independent-compute-corpus.md) | corpus and runner source implemented host references and SPIRV checked native link and run pending | `experiment/v03-independent-compute-corpus` |
| [X01](x01-public-boundary.md) | research only public contract blocked | `review-next/x01-direct-native-agc-compute-comparison` |
| [X02](x02-public-boundary.md) | research only missing runtime driver contract | `review-next/x02-rocm-and-hip-runtime-portability` |
| [X03](x03-public-boundary.md) | research only alternative toolchain boundary | `review-next/x03-cuda-compatibility-or-source-translation` |
| [X04](x04-public-boundary.md) | research only separate IO platform boundary | `review-next/x04-ssd-i-o-and-non-compute-special-hardware` |
| [X05](x05-public-boundary.md) | client owned kernel and graph scope | `review-next/x05-ai-kernel-and-application-opportunities-kept-` |
| [X06](x06-public-boundary.md) | distributed client and transport scope | `review-next/x06-multiple-ps5-inference-boundary` |

## Remaining boundary and rollback

Native admission requires new owner authorization. Begin with the standalone
corpus, then numeric/readback, synchronization, memory pressure and bounded
stability comparisons; keep independent shader, queue and memory cohorts.
MOSS timing is not the sole acceptance criterion. General H3 and bounded LICM
remain alternatives; historical `cumulative-idle` remains unchanged.

Roll back by selecting the declared control patch/profile for the affected
mechanism and rebuilding with matching adapter and source provenance. Do not
replay an ambiguous submission or free quarantined memory. Required completion,
visibility, zeroing and checked cleanup remain intact. Leave an uncertain native
resource graph for ordinary OS close; no force-reset recovery is introduced.

Private artifacts stay in `.local` on the producing worktree; the public report
contains the relevant evidence counts and digests for remote readers. It does
not require access to those local paths to distinguish completed PC checks from
unperformed native tests.
