# X03: CUDA compatibility or source translation

Status: `research-only-alternative-toolchain-boundary`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

CUDA binaries and NVIDIA-specific matrix instructions are not native AMD execution. Translation can reuse algorithms but cannot supply missing PS5 instructions or runtime services.

HIP source translation does not supply missing PS5 HIP/HSA runtime semantics. CUDA native binaries target a different ISA, and a new compatibility stack has no demonstrated reuse or economic advantage over the existing shared Vulkan path.

Current implementation outcome: No CUDA binary execution or compatibility runtime.

## Admission and verification boundary

Choose a bounded source-level kernel subset with usable licensing, translate to a supported backend, compare full numerical semantics and quantify engineering cost; runtime support must satisfy X02 before HIP execution can be claimed.

Offline verification scope: Public source/license inventory and algorithm-level mapping to supported Vulkan operations.

Adopt only if: A specific reusable kernel and lower total implementation cost than a direct Vulkan port.

Rollback/withdrawal: Use the Vulkan source implementation and avoid dependence on proprietary runtime code.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)
- [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
