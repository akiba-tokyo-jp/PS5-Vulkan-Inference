# X04: SSD I/O and non-compute special hardware

Status: `research-only-separate-IO-platform-boundary`. This independent branch records a feasibility boundary;
it does not claim an implemented runtime or an achieved speedup.

## Current source finding

Sony publishes custom I/O, SSD and audio/ray hardware, but no public evidence here establishes using those blocks as general AI matrix engines or a direct tensor streaming route.

No public native service contract in the inspected driver exposes PS5 storage/decompression hardware as a general matrix accelerator. Weight-loading gains would be IO/startup results and cannot be credited to warm GPU instruction throughput.

Current implementation outcome: No new SSD, decompressor or special-unit driver.

## Admission and verification boundary

Identify a public licensed API, owned buffers, completion and coherency guarantees; prepare host IO failure/format fixtures and separately measure load and warm compute phases under later authorization.

Offline verification scope: Public API availability and offline load-path/source inventory only.

Adopt only if: A supported interface and a measured load bottleneck, without replacing proven memory visibility.

Rollback/withdrawal: Keep existing loading and no special-unit dependency.

No PS5 connection, native execution, application relink, deployment or CI was
performed. Persistent caches remain disabled. Unknown interfaces and separate
client/transport work are not filled with speculative driver stubs. The shared
Vulkan backend remains the current route.

## Pinned references

- [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md)
- [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h)

See the [original candidate inventory](driver-architecture-review-20261022.json)
and [complete development coverage](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/review-next/combined-offline-driver/docs/experiments/driver-development-offline-coverage-20261023.md).
