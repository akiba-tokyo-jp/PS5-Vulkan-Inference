# X05: AI kernel and application opportunities kept separate

Status: `client-owned-kernel-and-graph-scope`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

Attention tiling, GEMM epilogues, LoRA/ControlNet reuse, Q4 FFN, KV layout, prefill/decode and CPU-to-GPU operator migration depend on algorithms and tensor shapes. They cannot all be implemented as transparent driver changes.

Graph fusion, quantization layout, weight reuse and model-specific GPU kernels belong to clients; this task changes shared compiler/runtime mechanisms without a model-name selector.

Current implementation outcome: No MOSS/LLM graph, attention, LoRA, ControlNet or KV-cache rewrite.

## Admission and verification boundary

A client session may optimize against the explicit driver profile with its own algorithm/quality oracle. Any shared compiler proposal must first show independent corpus benefit and non-regression.

Offline verification scope: Specify equivalent operators and shapes, CPU references and traffic/dispatch models in the client repository; this audit makes no client edits.

Adopt only if: Client-owned correctness and performance evidence; no model-name rules enter the driver.

Rollback/withdrawal: Keep the current application and shared-driver boundary.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md)
- [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json)
- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
