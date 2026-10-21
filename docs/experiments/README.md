# Independent driver experiments

This guide organizes experiments in the inference-driver derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Credit upstream
work separately from downstream measurements; see [UPSTREAM.md](../../UPSTREAM.md).

## Current source and acceptance

The [offline architecture review](../ps5_driver_architecture_review.md) records
all 51 candidates identified in the current bounded audit, with a
[source/evidence inventory](driver-architecture-review-20261022.json).
The owner's current console-testing prohibition applies to future experiments;
historical completed native results below do not authorize another launch.
Candidate branch names are plans until an independent implementation exists.

| Source | Purpose | Status |
| --- | --- | --- |
| `fix/ps5-completion-snapshot` | Correct stale submitted-sequence reconstruction | Separate correctness patch; deterministic/native evidence in the report |
| `experiment/ai-submit-wait-qualification` | Same fix plus optional idle completion return | Tests executed; default off and unadopted |
| `experiment/ai-submit-wait` | Initial completion experiment | Historical uncorrected series; do not adopt or pool its timings |
| `experiment/ai-profile` | Initial model-independent measurement | Historical preparation/minimal-probe series |
| `experiment/hw-validation` | Bounded actual ISA/resources/numeric fixture and cache-isolated comparison | Native evidence infrastructure |
| `experiment/hw-mixed-fma` | H1 half-select before F32 widening | Standalone gains; integrated selectable source; independent evidence retained |
| `experiment/hw-q4-loads` | H3 compiler arm: late invariant addressing | Standalone gains; integrated selectable source; independent evidence retained |
| `experiment/hw-combined` | H1 then H3 with a matched 256-dispatch control | Separate native/client results; retained opt-in options |
| `experiment/hw-cumulative-idle` | H1/H3 plus cached idle completion | Standalone driver gains; selectable source integrated; tail limits explicit |
| `experiment/hw-wave-resources` | H2 resource/wave sweep | Global override withdrawn; faster wave depends on shape |
| `experiment/hw-coherency-ranges` | H4 copy/visibility policy | Runtime changes deferred pending critical-path evidence |
| `experiment/hw-pipeline-cache` | H5 cache policy | Test isolation implemented; persistent-cache rollout deferred |
| Remaining catalog branches | One proposed improvement each | Plans/research unless their own evidence establishes otherwise |

The [current report](submit-wait-qualification.md) retains the failed LLM
CPU-reference NRMSE gate, unresolved tail acceptance, unchanged practical MOSS
time, and original-service restoration. Completed tests are not acceptance.
The default branch integrates selectable driver source, manual qualification
tools and selected evidence. Independent qualification branches retain the
original single-factor source and immutable comparison conditions.

The [hardware compiler report](hardware-compiler-qualification.md) records the
new independent compiler candidates, selected kernel timing uncertainty,
application regressions, the retained failed LLM reference gate and rollback.
These experiments do not inherit acceptance from the completion series.

## Immutable baselines

The original planning baseline is tag `ai-gpu-experiments-v1`, commit
`3054eb1061a9e81af6e65a8703e17b2c4f8f4b23`. Never force-update it. The original
specification pin and creation tips in [branches.json](branches.json) are
historical records, not current implementation status. [catalog.json](catalog.json)
contains the original 18 proposal IDs, benchmark groups, and admission criteria.

A correctness prerequisite may become the common baseline for a new performance
series. This happened for the snapshot fix: both new arms contain it; the
optional fast path is the single changed performance factor. Never pool old
uncorrected samples or make a candidate appear faster by changing its control.

## Reproduce an experiment

1. Select the exact source branch/revision and inspect its plan and change.
2. Pin SDK, Mesa, archives, SELF, shaders, models, fixtures, precision, queues,
   cache axes, budgets, and application objects.
3. Perform appropriate manual host checks. CI and `make ci` are prohibited.
4. Start console work only in the authorized scope, with a minimal native
   fixture, one exact actual owner, idle GPU, and saved original application.
5. Change one factor, retain required cache/fence/barrier/lifetime contracts,
   and collect warmups, independent launches, medians, p95, and all tail samples.
6. Read back complete outputs. A hash alone does not replace finite/reference
   checks, placement proof, quality gates, or full selected tensor comparisons.
7. Restore the original SELF/settings and verify numerical admission, owner,
   ready state, and zero jobs. Disclose a freshly restarted unloaded-model state.
8. Record each gate as passed, failed, unverified, or inapplicable. Keep
   unaccepted candidates default off; preserve failed results.

Use the deployed MOSS service's real contract. Do not restore an obsolete
four-attempt limit. WAI 117.600 s is a historical single observation for a
different model/20-step workload and is not a MOSS warm control.

## Offline planning tools

On branches carrying a plan, the existing helper can inspect supplied records:

```powershell
python tools/ai_experiment.py list
python tools/ai_experiment.py check ffn-q4-gemm
python tools/ai_experiment.py compare .local/ai-experiments/ffn-q4-gemm/result.json
```

`check` validates plan consistency, not GPU safety or speed. `compare` reads a
provided record without launching inference; an untouched template returns
`not_run`. It rejects incompatible fixtures/cache layers, insufficient or
nonfinite measurements, missing gates, and baseline mismatches. Precision
differences must be declared and do not automatically establish equal quality.

Each original plan branch has `plan.json`, `verification.md`, and an unmeasured
`result.template.json` under its experiment directory. The original templates
and creation commits remain immutable historical versions. Do not fill empty
timings with estimates or copy one workload's evidence into another.

## Record boundaries

Use separate records for full-image time, kernel time, prefill, decode, and
each cache state. Record image dimensions/steps/CFG/sampler/sigmas/seed/LoRA/
ControlNet, or LLM prompt/generated/context lengths, batch/ubatch, offload,
tokenizer, and KV types. Microbenches use a fixed generator/shape manifest
instead of pretending to have a model hash.

Archive/SELF hashes distinguish driver/compiler variants. Keep source/model/
fixture identities and declared differences explicit. Raw logs, private paths,
addresses, prompts, credentials and credential hashes, weights, and binaries
must remain private. Selected sanitized JSON may be committed after review.

## Proposal map

| Layer | Original experiment IDs |
| --- | --- |
| Measurement | `profile` |
| GPU/application math | `ffn-q4-gemm`, `attention-tiles`, `epilogue-fusion`, `fp16-fp32-acc` |
| Memory/caches | `memory-pool`, `pipeline-cache`, `kv-cache` |
| LLM/application execution | `llm-prefill`, `llm-decode`, `cpu-encoder`, `multi-ps5` |
| Shared compiler/driver | `aco-nir`, `submit-wait` |
| Separate platform research | `agc-compute`, `async-compute`, `rocm-hip`, `cuda-compat` |

Unaccepted branches stay separate from default implementation. Combined
optimizations need a new integration comparison after individual acceptance;
their percentage savings cannot simply be added. Upstream game roadmaps are
historical context and do not authorize unrelated console work here.
