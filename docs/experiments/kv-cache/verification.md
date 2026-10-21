# KV-cache layout and append: isolated verification plan

This experiment belongs to PS5 Vulkan Inference, an unofficial downstream
derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
See [upstream provenance](../../../UPSTREAM.md), the [common experiment guide](../README.md),
and the [AI specification](../../ps5_ai_gpu_optimization_spec.md).

## Scope and original baseline

- Branch: `experiment/ai-kv-cache`.
- Original baseline: `ai-gpu-experiments-v1` / `3054eb1061a9e81af6e65a8703e17b2c4f8f4b23`.
- Target layer: Application / Attention kernel; source project: LLM.
- Kind: `planned_experiment`; default-enabled state remains false.

The plan JSON retains its original creation/authorization flags and pinned
specification. This English revision changes documentation only; it makes no
new implementation, console measurement, or acceptance claim. Existing source
and result-template bytes are preserved. Read any separate measured record
before interpreting the original planning status as the branch's whole history.

## One changed factor

KV layout or append method only; KV type fixed.

| Control A | Candidate B |
| --- | --- |
| Existing cache with identical context/GQA/KV type | Improve contiguity/locality at identical precision; quantized KV is a separate series |

Prerequisite: First fix the selected LLM commit/GGUF/tokenizer/offload/KV type and single-device pp/tg baseline.

Do not combine another optimization or upgrade a pin in the same comparison.
A correctness prerequisite can define a new common series, with that fix on
both arms and old samples kept separate. Never rewrite baseline tags/history.

## Manual offline checks

```powershell
git switch experiment/ai-kv-cache
python tools/ai_experiment.py check kv-cache
python tools/ai_experiment.py compare docs/experiments/kv-cache/result.template.json
```

These commands inspect the supplied plan/record; they are not inference or
hardware benchmarks. An untouched template stays `not_run`, with empty times
and null gates. The checker cannot establish GPU safety, quality, or speed.
Do not invoke GitHub Actions, another CI, or `make ci`.

## Later measurement protocol

1. Establish exact source/diff, SDK/toolchain, archive/SELF, shader, model/input,
   precision, memory budgets, queues, and cache conditions under B0.
2. Verify the original application and control first. Start hardware work with
   a model-independent native case and one idle, independently identified owner.
3. Use benchmark groups **B2 / B6 / B7 / B8** with alternating order and at least five
   valid warm samples per arm in the same workload/cache layer. Record launch
   count, warmups, medians, ranges, p95, all tails, and unavailable counters.
4. Retrieve full outputs and retain all predeclared numerical, quality,
   completion, capacity, and stability checks. Never time an error as a fast run.
5. Keep full-image, kernel, prefill, and decode records separate. The allowed
   condition differences are **none**; other conditions must match.
6. Store private raw evidence locally. Publish only sanitized metrics and pins;
   no endpoints, prompts, credentials/hashes, model weights, images, or binaries.

Preserve the deployed MOSS service's actual contract, including its current
unlimited generation setting; do not reapply an older trial's attempt cap.
The broad research catalog is not permission to start an unrelated console
experiment. Current common-driver qualification has its own source and gates.

## Success, withdrawal, and restoration

Success target: Meet long-context capacity/bandwidth objectives, no pp/tg regression, 0 retained leaks.

Withdrawal condition: Restore layout on changed context/type comparisons, quality failure, or worse capacity.

Targets are proposals, not promised gains. A noise-level difference or failed
quality/latency/capacity gate does not qualify a speedup. Keep the switch off
until every required gate is accepted. Preserve regressions and unknowns.

Restore the matching verified SELF/archive/configuration/shaders/cache after
ordinary idle shutdown. Uncertain GPU completion retains the resource graph
for normal OS close. Never force-kill, reset the GPU, free ambiguous backing,
modify firmware/system registration, or automatically retry uncertain work.

The [latest driver report](../submit-wait-qualification.md) records the separate
shared-completion experiment, failed CPU-reference NRMSE, unresolved tail gate,
and restored MOSS. Its measurements do not qualify this proposal automatically.
