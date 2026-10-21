# Pipeline cache experiment

Branch: `experiment/hw-pipeline-cache`. The current MOSS launch explicitly
disables Mesa's persistent shader cache and creates its compute pipelines
without an application `VkPipelineCache`. Already resident pipelines are reused.
A disk cache cannot accelerate their warm arithmetic. This branch preserves
that production policy and the shared compiler qualification fixture.

Compiler A/B now disables persistent caches before Vulkan/LLM backend
initialization. Frozen native fixture sources record that cache policy; LLM
logs and comparisons report whether it was recorded at runtime. This is an
experimental isolation improvement, not a cold-start speed claim. It prevents
an unmodified cache identity from obscuring a changed compiler. Source pin,
patch, defines, archive, shader, and SELF digests remain separately recorded.

Before a cache-enabled release, assign a distinct compiler/build identity using
the pinned driver's supported build-ID mechanism and verify the returned
pipeline-cache UUID. Preserve application-specific physical-device/allocator
members when rebuilding it. Never substitute the generic physical-device
object into MOSS or hash an archive including its own generated identity in a
circular build recipe. Do not enable a persistent cache by overriding a
client's explicit disable setting.

Further startup work requires an isolated cache namespace and measured pipeline
creation time. Compare empty-cache, disk-warm/process-cold, and pipeline-resident
states independently; verify shader/specialization/UUID identity, invalid-cache
fallback, size bounds, and unwritable-path recovery. Adopt only with repeatable
cold savings and unchanged warm quality/latency. Retain compile-on-demand on
mismatch. Warm speedup, persistent hit rate, corrupted-cache recovery, and cache
compatibility of these experimental archives are not established. See the
[qualification report](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/docs/experiments/hardware-compiler-qualification.md).
CI and GitHub Actions remain prohibited.
