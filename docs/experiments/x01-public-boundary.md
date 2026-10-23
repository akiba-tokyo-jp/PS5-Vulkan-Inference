# X01: Direct native AGC compute comparison

Status: `research-only-public-contract-blocked`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

The current Vulkan driver already reaches AGC for native submission. Bypassing Vulkan would additionally require a public shader ABI, descriptors, dispatch and synchronization implementation; it does not unlock arithmetic hardware.

The Vulkan winsys already submits PM4 through public native AGC service declarations. Direct compute queue ownership, initialization, hazards and coexistence cannot be inferred from a submission function or private Sony SDK.

Current implementation outcome: No new native compute backend.

## Admission and verification boundary

Provide publicly usable queue/shader ABI, license provenance, ownership and synchronization model, host encoding/link fixtures, then separately authorize a bounded standalone A/B against the same SPIR-V-derived arithmetic.

Offline verification scope: Public contract inventory and host command/ABI comparison; no proprietary SDK dependency and no native execution.

Adopt only if: A legal public interface and measured incremental benefit justify maintenance; otherwise keep shared Vulkan.

Rollback/withdrawal: Keep the Vulkan backend and exact public API behavior; never replace it merely on theoretical appeal.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c)
- [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c)
- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)
- [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
