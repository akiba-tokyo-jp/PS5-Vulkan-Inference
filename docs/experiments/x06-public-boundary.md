# X06: Multiple-PS5 inference boundary

Status: `distributed-client-and-transport-scope`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

The native winsys exposes no cross-console GPU memory or external-fd sharing. Additional consoles do not create a larger coherent local GPU heap.

A local Vulkan device does not expose another PS5 as coherent GPU memory. Distribution requires separately owned transport, scheduling, model partitioning and failure recovery.

Current implementation outcome: No multi-console transport or distributed inference.

## Admission and verification boundary

Specify public transport and per-console ownership, transfer/compute overlap and failure semantics; validate a CPU transport model and cost model before any separately authorized multi-console program.

Offline verification scope: Offline communication/partition cost model only; no remote console access.

Adopt only if: A client-specific measured scale-out benefit and explicit network/ownership contract.

Rollback/withdrawal: Use independent single-console execution and keep the local driver unchanged.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md)
- [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json)
- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)
- [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
