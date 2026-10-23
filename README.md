# PS5 Vulkan Inference

**An unofficial downstream derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan), focused on reusable PS5 Vulkan/RADV driver improvements for image generation and LLM inference.**

The original PS5 Vulkan drivers, hardware probes, native tooling, and their
development history come from the upstream project. This repository adds
inference-oriented specifications, isolated driver experiments, and bounded
qualification tools. The upstream PS5 RADV port is maintained in
[mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa).
See [upstream provenance and credits](UPSTREAM.md) before attributing work.

This independently maintained private repository is a source-code derivative.
It does not claim Sony or AMD endorsement, ownership of the upstream work, or
GitHub's formal parent/fork relationship. Existing license notices still apply.

## Purpose

Develop common driver mechanisms usable by MOSS Image, GGML/llama.cpp, and other
Vulkan clients on a PS5. Begin with model-independent tests, then validate real
applications without changing their models, shaders, precision, or allocator
policy in the same comparison. Application-specific kernel tuning is a separate
layer of the research specification.

```mermaid
flowchart TD
  A[Any Vulkan client] --> B[Vulkan API]
  B --> C[Statically linked PS5 RADV]
  D[SPIR-V] --> E[Mesa NIR and ACO]
  E --> C
  C --> F[PS5 winsys: memory, submission, completion]
  F --> G[Existing AGC and kernel services]
  G --> H[PS5 custom AMD GPU and shared GDDR6]
```

PS5-specific assumptions must be established by capability queries and bounded
tests. A NAVI21 compatibility name does not turn the console into a PC graphics
board. Native RADV is linked into each title; this project does not install a
desktop AMD driver or replace PS5 firmware.

## Architecture review and remaining improvement candidates

The [2026-10-22 architecture review](docs/ps5_driver_architecture_review.md)
records 51 candidates across build/platform design, queues, synchronization,
memory, transfers, compiler policy, observability and alternative backends.
The previous bounded improvements do not establish that the upstream driver
needs no further work. Replacement-level designs and every identified candidate,
including deferred and client-owned ideas, are retained in the
[source-audit inventory](docs/experiments/driver-architecture-review-20261022.json).
The current owner instruction prohibits console testing. This review used
source/public documentation and CPU-only stubs; that review changed no runtime code,
driver activation or cache policy and started no CI.

## Offline development after the architecture review

The [remaining 27-candidate PC follow-up](docs/experiments/pc-remaining-work-20261023.md)
extends that control on `pc-next/combined-followup`. Each independent check and
correction has its own `pc-next/*` branch. It adds executable source fixtures,
bounded policy prototypes, build/provenance fixes and an explicitly selected
ACO recomputation candidate. The report separates actual driver source changes
from CPU models and missing public backend contracts. It does not activate a
driver in MOSS or any other application, enable persistent caches, or qualify
PS5 performance. Console operations and CI remain prohibited.

The [complete 51-candidate development report](docs/experiments/driver-development-offline-coverage-20261023.md)
records independent verification branches, implemented source changes, existing
mechanisms retained after checks, and missing public-contract/client boundaries.
The combined candidate is on `review-next/combined-offline-driver`; it is not a
new native-qualified release or an activated application driver.

All three explicit development recipes cross-compiled all eight affected
translation units on PC in two stages and passed generic ABI 3 adapter and exact
semantic cache-identity checks. Nineteen composed-source CPU check groups also
passed. Historical H3 and bounded LICM remain alternatives; the historical idle
mechanism is preserved. Source revisions, archive identities,
host evidence and remaining native gates are in the report. PS5 connections,
native execution, application relinks and CI were zero; persistent caches stay
disabled. See [offline integration recipes](docs/experiments/offline-development-integration.md).

## Integrated shared-driver improvements

The objective is a faster reusable Vulkan/RADV driver for any PS5 client.
Standalone driver gains and bounded non-regression determine source integration;
MOSS whole-image speed is not a merge gate. Applications can tune their own
kernels and graphs against the [shared integration contract](docs/driver_integration_contract.md).

| Mechanism | Model-independent measured effect |
| --- | --- |
| H1 + H3 compiler profile | 256x256/local-64 FP16-input/F32-accumulation GPU time reduced 19.28% in Wave32 and 23.08% in Wave64; five independent launch pairs |
| Cumulative cached completion | Completed-fence hot-query equivalent median 350.4344 ns to 31.6172 ns; paired time reduction 90.975%; five new independent pairs |
| Generic regression | Exact outputs, copy, timeout, fragmentation and concurrency checks pass; all 24 matrix intervals support less than 5% time increase; some general tail intervals remain inconclusive |

These are qualified mechanisms and bounded test scopes, not a claim that every
inference is 19% or 91% faster. Keep profile activation explicit, persistent
caches isolated, full-model quality/tail limitations visible, and original
client artifacts available. See the [cumulative results](docs/experiments/hardware-cumulative-idle.md).
The source interface is [build_profile.py](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/driver/mesa/build_profile.py).

## Earlier completion qualification

The completion experiment uses Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0` (26.2.0). A separate correctness fix
rechecks the submitted sequence before reconstructing a GPU completion marker.
The optional speed path reuses already-observed completion for an idle queue.

| Qualification | Observed result |
| --- | --- |
| Deterministic concurrent snapshot model | Original: 5 false completions in 24 schedules; fixed variants: 0 |
| Standalone repeated A/B | Five independent launch pairs; exact integer, copy, and reference GEMM outputs |
| Continuous submission | 30 minutes per arm; 4,673,547 stress submissions combined; zero errors |
| Completed-fence query equivalent | 350.282 ns to 34.8005 ns; a hot-loop result |
| MOSS warm generation | Existing 44.839066 s; candidate median 44.839260 s; no practical speedup |
| MOSS output and memory | All 12 images identical; equal pool use; zero warm current-use growth |
| Small LLM driver delta | All 7,392,000 compared GPU logit values identical |
| LLM CPU-reference quality | Failed: NRMSE 1.159915%, exceeding the predeclared 1% limit |
| Tail latency | Strict non-regression not established |

**The earlier series did not qualify production-wide quality or tail behavior.** A faster fence query
does not establish faster inference. Full Vulkan CTS, production-size LLMs,
long KV contexts, and lifetime stability are outside these bounded results.
The original MOSS service was restored after testing.

Read the [qualification report](docs/experiments/submit-wait-qualification.md)
for timings, artifact digests, failed gates, and restoration details. Upstream
graphics/CTS results are historical upstream evidence, not new tests by this fork.

## Hardware compiler experiments

Two separate shared compiler changes now have native evidence: selecting half
values before F32 widening (H1), and late loop-invariant addressing (H3 compiler
arm). Five independent launch pairs per candidate passed full matrix readbacks.
At 256x256, half-input GPU time improved 10.80-14.23% for H1 and 7.65-12.39%
for H3; synthetic-nibble results are not production GGML Q4_0 performance.
Each arm also passed 1,048,576 additional half-encoding diagnostic outputs.

Small-LLM GPU A/B logits remain exact, but the same 1.159915% CPU-reference NRMSE
still exceeds 1%. No practical LLM acceleration is established. Both compiler
patches are integrated as **selectable shared-driver source**; activation is
explicit and full-model acceptance remains separate. MOSS driver-only timing,
unchanged-image/memory checks, source pins, branch decisions and original-service
restoration are recorded in the [compiler qualification report](docs/experiments/hardware-compiler-qualification.md).
Fresh MOSS medians are 44.855207 s (control), 44.862632 s (H1), and 44.839622 s
(H3), against the existing 44.839066 s observation: no practical whole-image
acceleration is qualified.
The global wave override is withdrawn after a shape-dependent reversal;
cache/barrier weakening and persistent-cache rollout are deferred.

See the [integration ledger](docs/experiments/hardware-integration-ledger.md)
for earlier changes, measured effects, enabled components and retained options.
The first combined profile is the corrected common driver plus H1/H3. The
follow-on cumulative profile also includes cached idle completion. Neither
profile activates unimplemented historical plans or application-specific tuning.

A separately controlled combined H1+H3 driver is also retained for future LLM
clients. Its longer-batch minimal, fresh MOSS/LLM comparisons and limits are in
the compiler report. One model's absent gain does not reject the options for
all inference workloads.

## Latest bounded revalidation

The [current-profile follow-on](docs/experiments/current-driver-revalidation.md)
adds 15 cumulative-versus-combined launch pairs, 15 independent four-profile
blocks, explicit float-control coverage, and six LLM model/context pairs.
Completed-fence query equivalent medians are 350.306 ns and 31.585 ns, a paired
90.953% time reduction. Detailed matrix effects and noninferior, regressed or
inconclusive generic intervals are in the
[fixed-cohort performance record](docs/experiments/current-driver-revalidation-performance.json).
These are bounded driver measurements rather than whole-inference speedups.

The fixed 15-block comparison uses half input with F32 accumulation at
256x256/local-64. Values below are paired GPU-time reductions against the
correctness-only control; each launch uses five warm 256-dispatch batches.

| Profile | Wave32 GPU-time reduction | Wave64 GPU-time reduction | Matrix conditions within the 5% noninferiority boundary |
| --- | --- | --- | --- |
| H1 | 12.824% | 14.254% | 23/24; one inconclusive |
| H3 | 8.002% | 12.743% | 24/24 |
| H1 + H3 + cached completion | 19.182% | 24.056% | 24/24 |

For each of these three profile/control contrasts, 33/42 generic metrics meet
the simultaneous noninferiority boundary, nine remain inconclusive, and zero
regressions above 5% are established. This does not establish universal
non-regression or change default activation. Confidence intervals and all
conditions are in the linked report.

All 46,656,000 compared LLM GPU values match between driver profiles; five of
six CPU-reference cases still fail equally on both profiles. Same-profile cache
reuse passes, while shared compiler-profile UUIDs keep persistent-cache release
unqualified. The interrupted 1,800-second repeated-lifecycle gate and full CTS
remain unqualified. The original application is restored, with ready/idle
services and its fresh load state recorded. Default activation is unchanged.

## Branches and source availability

| Branch | Role |
| --- | --- |
| `main` | Integrated selectable shared-driver profiles, manual qualification tools, English specifications and selected evidence |
| [fix/ps5-completion-snapshot](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/fix/ps5-completion-snapshot) | Separate completion correctness fix |
| [experiment/ai-submit-wait-qualification](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-submit-wait-qualification) | Opt-in fast path, native runners, and qualification |
| [experiment/hw-validation](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-validation) | Minimal ISA/resource/numeric fixture and offline compiler comparison |
| [experiment/hw-mixed-fma](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-mixed-fma) | H1: optional half-selection conversion folding |
| [experiment/hw-q4-loads](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-q4-loads) | H3 compiler arm: optional conservative late LICM |
| [experiment/hw-combined](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-combined) | Separate H1+H3 composition, longer-batch minimal tests and fresh client comparisons |
| [experiment/hw-cumulative-idle](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-cumulative-idle) | H1/H3 plus the prior idle-completion mechanism; generic driver comparison and source profiles |
| `experiment/hw-wave-resources`, `experiment/hw-coherency-ranges`, `experiment/hw-pipeline-cache` | Independent sweeps/policy decisions; see the compiler report |
| Other `experiment/ai-*` branches | Independent plans or experiments; existence is not acceptance |

Main includes the integrated shared-driver implementation. Independent branches
retain each original factor, control and comparison.
Keep profile activation explicit. Follow the
[experiment guide](docs/experiments/README.md) to select a matching source,
control, and result series.

## Read and reproduce

1. Read [DOWNSTREAM.md](DOWNSTREAM.md) for scope and source/evidence boundaries.
2. Use the [documentation index](docs/README.md) to find the current specification
   and the inherited platform references.
3. Follow [getting started](docs/GETTING_STARTED.md), then the relevant native
   runner guide on its implementation branch.
4. Pin the SDK, Mesa archive, application objects, model, fixture, and cache
   conditions. Manual host checks and console evidence are separate gates.
5. Run console tests only within the owner's authorized scope, with one known
   native GPU owner and a saved original application to restore.

The [GPU hardware and instruction study](docs/ps5_gpu_hardware_optimization.md)
compares the PS5 profile with desktop RDNA 2 and ranks shared compiler, resource,
memory, and cache improvements. It separates existing measurements from future
verification designs and conditional estimates.

GitHub Actions and every other CI system are disabled/prohibited for this
downstream. Do not dispatch workflows or run `make ci`. Documentation updates
use offline language, link, provenance, and evidence checks; they do not launch
PS5 programs or rerun performance tests.

## License and attribution

The inherited project uses GPL-3.0-or-later notices; individual components keep
their own licenses, including Mesa-derived MIT patches and the LGPL broker.
See [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [UPSTREAM.md](UPSTREAM.md).
Preserve source headers and third-party notices. No proprietary Sony SDK,
console runtime binary, credential, model weight, or private raw capture is
distributed here.
