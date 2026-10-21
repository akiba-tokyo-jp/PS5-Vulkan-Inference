# Independent optimization branches and verification

Entry point for branching each improvement from the same fixed baseline and comparing it without other changes.
The initial phase prepared plans, result templates, and record validators.
The owner subsequently confirmed PS5-side completion and authorized development/hardware verification, now limited to shared MOSS/LLM
Vulkan driver acceleration. Application-specific FFN changes are not adopted.
The minimal probe/control is on `experiment/ai-profile`; the first driver change is on
`experiment/ai-submit-wait`. Consult branch measurements; other plans are not completed implementations.
Original specification: [GPU optimization specification](../ps5_ai_gpu_optimization_spec.md).

## Baseline and branches

- Shared baseline tag:`ai-gpu-experiments-v1`. Never force-update or delete it.
- Each `experiment/ai-*` branches directly from the same tagged commit, not another improvement branch.
- Only the shared minimal-measurement foundation commit may be incorporated into implementation branches. Do not mix other acceleration factors.
- [catalog.json](catalog.json) defines IDs, branches, targets, test groups, and adoption criteria.
- Main's `branches.json` records the fixed baseline commit and creation-time tips. Do not overwrite creation records as tips advance.
- Main manages the baseline/catalog; commit each experiment only to its corresponding branch.
- Do not claim existing MOSS kernel 15 was newly implemented/remeasured. Compare only the new change's contribution.

List branches locally with:

```powershell
python tools/ai_experiment.py list
git branch --list 'experiment/ai-*'
```

Use any available Python 3 executable. No extra packages required.
Manual host checks for the shared record validator: `python tests/test_ai_experiment.py`.
Test data is synthetic, not PS5 performance evidence.

## Checks on each branch

Example: inspect the FFN plan. These commands use neither PS5 nor network.

```powershell
git switch experiment/ai-ffn-q4-gemm
python tools/ai_experiment.py check ffn-q4-gemm
git diff ai-gpu-experiments-v1...HEAD --stat
```

Each branch contains 3 files in `docs/experiments/<ID>/`:

| File | Purpose |
| --- | --- |
| `plan.json` | Baseline commit, changed factor, target layer, prerequisites, tests, adoption, prohibitions |
| `verification.md` | Improvement-specific control/candidate settings, sequence, recovery |
| `result.template.json` | Unmeasured result scaffold: empty timing arrays, null decisions; no invented speed values |

A successful `check` establishes plan consistency only, not performance, functionality, or hardware safety.
Upstream active documents include console work, but it is outside this request and must not be executed.

## Independent comparison procedure

1. Under the owner's resumption authorization, first verify the control using model-independent minimal Vulkan. Do not overlap GPU titles; verify the actual native owner. CI remains prohibited.
2. Meet branch prerequisites and change only one driver factor. ROCm/CUDA-compatibility research branches require a separate runtime-feasibility decision.
3. WAI/MOSS/LLM are separate source projects; this repository alone does not execute those models. Fix target source commit/diff hash and binary/model/fixture hashes per experiment.
4. Build A=added improvement OFF and B=only that improvement ON from the same app source. Hold existing kernels/settings fixed. Do not confuse the baseline-tag probe with deployed WAI/MOSS binaries.
5. Verify improvement-OFF controls against the same existing artifact every time. Do not enable the added change in the control. Updating main or incorporating another branch starts a new comparison series.
6. Run the plan's selected B0–B8 tests and separate cache states. Historical WAI 117.600 seconds is n=1 reference data, not a new repeated-comparison control sample.
7. After future measurement, copy the template to `.local/ai-experiments/<ID>/result.json` or similar and retain original evidence locally. Do not commit personal paths/endpoints/tokens/raw logs/binaries/models.
8. Supply at least 5 samples per arm in the same cache stratum to `compare`. Insufficient independent launches remain unadopted exploration. Preserve the deployed MOSS version's actual contract; do not reintroduce an old trial's 4-attempt cap into current service.
9. Human review covers numerics, quality, capacity, stability, and uncertainty. On slowdown/quality failure/ownership anomaly, disable the switch and restore the previous verified artifact normally.

Commands only validating future records and comparing medians:

```powershell
python tools/ai_experiment.py compare .local/ai-experiments/ffn-q4-gemm/result.json
```

`compare` reads records only; it starts no external program and uses no network.
Unmeasured templates return `not_run`. Measured records reject missing conditions, mismatched fixtures/caches, nonpositive/nonfinite times, unverified gates, or baseline-commit mismatches.
Only precision-change branches permit declared precision differences; equal quality is still not automatically established.
Track driver/compiler/shader differences with per-arm artifact hashes/external manifests; do not hide mismatches in common conditions.

`settings` records complete workload settings: image width/height/steps/CFG/sampler/sigmas/seed/LoRA/ControlNet; LLM prompt/generated/context tokens, batch/ubatch, offloaded layers, KV type, tokenizer.
For small matrices record M/N/K/layout/strides; memory tests record sizes/read-write accounting; dispatch tests record repetitions/submission units.
For model-free microbenchmarks, `model_sha256` is the fixed generator/shape-manifest hash; document this in settings.
Each record covers a workload/cache stratum/primary metric. Do not mix kernel/whole-image time or prefill/decode.

## Preserve CI and hardware prohibitions

Keep GitHub Actions disabled in repository settings. Do not dispatch workflows or start any other CI.
Do not run `make ci`. Only manual local record validation is allowed.
Current work performs no deployment, launch, shutdown, generation, console-log collection, or GPU-control changes.
Successful branch creation/host checks do not lift these restrictions.

Branches need not reset to the common tag; keep unadopted branches unmerged into main to preserve isolation.
Measure combined improvements separately on a dedicated integration branch after individual adoption; do not add individual speedup percentages.

## Branch catalog

| Priority | Improvement | Independent branch |
| --- | --- | --- |
| P0 | Measurement/shape profiling | [experiment/ai-profile](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-profile) |
| P1 | FFN Q4 matrix products | [experiment/ai-ffn-q 4-gemm](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-ffn-q4-gemm) |
| P1 | Attention tile tuning | [experiment/ai-attention-tiles](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-attention-tiles) |
| P1 | Workspace/fragmentation | [experiment/ai-memory-pool](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-memory-pool) |
| P2 | Epilogue/copy fusion | [experiment/ai-epilogue-fusion](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-epilogue-fusion) |
| P2 | FP16 data/FP32 accumulation | [experiment/ai-fp 16-fp 32-acc](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-fp16-fp32-acc) |
| P2 | Persistent pipeline cache | [experiment/ai-pipeline-cache](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-pipeline-cache) |
| P2 | LLM Prefill | [experiment/ai-llm-prefill](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-llm-prefill) |
| P2 | LLM Decode | [experiment/ai-llm-decode](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-llm-decode) |
| P2 | KV-cache layout/append | [experiment/ai-kv-cache](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-kv-cache) |
| P3 | Staged CPU-encoder offload | [experiment/ai-cpu-encoder](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-cpu-encoder) |
| P3 | Local ACO/NIR improvements | [experiment/ai-aco-nir](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-aco-nir) |
| P3 | Submission/wait policy | [experiment/ai-submit-wait](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-submit-wait) |
| P4 | Limited AGC Compute comparison | [experiment/ai-agc-compute](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-agc-compute) |
| P4 | True asynchronous Compute | [experiment/ai-async-compute](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-async-compute) |
| P4 | Multi-PS5 request distribution | [experiment/ai-multi-ps 5](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-multi-ps5) |
| Deferred | ROCm/HIP runtime research | [experiment/ai-rocm-hip](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-rocm-hip) |
| Deferred | CUDA compatibility/HIPIFY research | [experiment/ai-cuda-compat](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-cuda-compat) |
