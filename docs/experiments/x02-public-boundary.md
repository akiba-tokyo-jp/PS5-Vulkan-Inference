# X02: ROCm and HIP runtime portability

Status: `research-only-missing-runtime-driver-contract`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

PS5 has no established amdgpu/KFD/HSA execution substrate in this native environment. HIP source similarity does not provide queues, GPUVM, loader ABI or compatible device libraries.

The current native platform supplies neither Linux KFD/HSA agents and queues nor a qualified AMDGPU/HSA code-object loading and memory-fault contract. A GPU family resemblance does not provide those interfaces.

Current implementation outcome: No ROCm or HIP runtime port.

## Admission and verification boundary

Establish publicly reusable code-object/compiler target, runtime queue and memory APIs, ABI licensing, CPU-only loader tests and a maintenance/performance budget before any console permission is requested. Reuse algorithm source through a supported Vulkan backend first.

Offline verification scope: Source/API dependency inventory against public implementations only; no installation or deployment.

Adopt only if: A complete public runtime dependency plan and clear advantage over existing Vulkan are required before investment.

Rollback/withdrawal: Keep Vulkan/RADV/ACO; do not present a HIP build as supported PS5 execution.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)
- [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md)
- [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
