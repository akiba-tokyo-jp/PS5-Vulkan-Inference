# Shared PS5 driver integration contract

This session develops reusable Vulkan/RADV driver and compiler mechanisms.
Application graph/kernel tuning belongs to the client's own development work.
MOSS, GGML/llama.cpp and future Vulkan clients have equal standing. No model
name, image seed, sampler, adapter, layer count or MOSS setting selects a driver
optimization. Fixed PS5 hardware permits platform guards; workload dimensions
and generated instructions still vary by client.

```mermaid
flowchart LR
  A[Any Vulkan compute client] --> B[SPIR-V and existing Vulkan API]
  B --> C[Mesa NIR and ACO compiler profile]
  C --> D[PS5 RADV allocation, submit and completion]
  D --> E[Existing native PS5 GPU services]
```

## Source integration and performance decisions

The owner's merge criterion is standalone driver improvement without an
established slowdown in other tested work. Use model-independent compute,
copy, dispatch, completion, timeouts, concurrency and memory behavior as the
primary assessment. Client tests check compatibility and regression; unchanged
image-generation time does not veto a useful compiler/synchronization change.
Do not claim whole-model gains from isolated kernel or query measurements.

Record source integration separately from default runtime activation, client
quality acceptance and hardware conformance. A preserved failed baseline
CPU-reference gate remains failed even when complete GPU A/B vectors are exact.
Uncertain non-regression intervals remain uncertain. Qualified selectable code
can be merged without declaring every client, precision mode or long context
qualified. The experiment branches retain each independent factor and control.

## Build-time profiles

`driver/mesa/build_profile.py` exposes platform/compiler mechanisms through an
explicit profile. It starts from pristine matching archive members, checks the
Mesa source/compile database, preserves all untouched member occurrences and
does not edit the vendor checkout, deploy or run the GPU.

| Profile | Included mechanisms |
| --- | --- |
| `control` | Completion-snapshot correctness prerequisite |
| `mixed-fma` | Control plus H1 half selection before F32 widening |
| `late-licm` | Control plus H3 conservative late loop-invariant addressing |
| `combined` | Control plus H1 followed by H3 |
| `cumulative-idle` | Combined plus the previously measured cached idle-completion path |
| `cumulative-gl2-mid-split` | `cumulative-idle` plus unobserved-submit `BOTTOM_OF_PIPE_TS` `GCR=0x000` / signaled `GCR=0x200` (`GL2_WB` without `GL2_INV`) completion markers, non-waiting initial preamble `INV_ICACHE` elision, and mid-chain unobserved-submit `GL2` retention (`INV_SCACHE \| INV_VCACHE` without `INV_L2`) |
| `cumulative-compute-gl2` | `cumulative-gl2-mid-split` plus non-graphics compute queue (`queue_family_index != 0` when `num_compute_queues_on_gfx > 0` and `ip[AMD_IP_COMPUTE].num_queues == 0`) CB/DB metadata + `CACHE_FLUSH_AND_INV_TS_EVENT` DRAM EOP poll elision and shared `GL2` retention across GPU-internal buffer barriers (honoring `HOST_WRITE` `INV_L2`, `HOST_READ` `WB_L2`, and non-MEC `<4 KiB` `PKT3_WRITE_DATA` `MEM_GRBM` fencing) |
| `cumulative-compute-gl2-cache` | `cumulative-compute-gl2` plus opt-in Blake3 profile-isolated persistent `disk_cache` `driver_id` and `VkPipelineCache` header UUID derivation (`RADV_PS5_PROFILE_CACHE_ID`) and atomic hit/miss/put telemetry (`radv_ps5_disk_cache_get_stats()`) |

Availability is not qualification. The current [driver report](experiments/hardware-compiler-qualification.md),
[cumulative report](experiments/hardware-cumulative-idle.md) and
[integration ledger](experiments/hardware-integration-ledger.md) state the measured
scope and integration status. Selectable source does not alter a running client.
The caller must relink the statically linked driver and keep its rollback SELF.

Supply `--mesa-source`, `--compile-commands`, `--archive`, `--original-reference`,
`--expected-base-sha256`, `--llvm-ar`, `--profile` and a fresh `--out`. The exact
reference archive at Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0` has SHA-256
`149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.
Client-native archives can retain their own platform/allocator members when the
members being replaced match that reference. Never substitute a complete generic
archive for a client's required native allocator or address contract.
`--capture-isa` adds the diagnostic executable query for controlled tests; it
is not required for a client deployment.

## Numerical and feature contract

H1 reduces redundant half-to-float conversions while retaining F32 accumulation
and shader floating-point controls. H3 reuses conservative Mesa LICM; volatile,
writable and unsafe speculative memory operations remain excluded. No new BF16,
INT8-dot, MFMA/WMMA, wave size or matrix-core capability is advertised. Preserve
subgroup requirements, alignment, native GPU-visible allocation and shader/table
address windows. A compatibility device name is not a desktop-GPU identity.

The idle path only returns completion already observed for the sampled submitted
sequence. Busy work still follows the required marker/flush path and the shared
snapshot correctness check. Under `cumulative-gl2-mid-split`, unobserved queue
submissions (`signal_count == 0`) retire their internal ring marker with
`BOTTOM_OF_PIPE_TS` and `GCR=0x000`, while host-signaled submissions
(`signal_count > 0`) emit `GCR=0x200` (`GL2_WB` without `GL2_INV`) so host
coherent reads observe dirty GPU L2 lines without evicting clean L2 working
sets, and non-waiting consecutive queue submissions retain `GL2` across
mid-chain preambles (`INV_SCACHE | INV_VCACHE`). Under `cumulative-compute-gl2`,
command buffers allocated from a non-graphics compute/transfer queue family
(`queue_family_index != 0`, where Vulkan forbids render passes and CB/DB
attachments even when `num_compute_queues_on_gfx > 0` maps the queue onto
`RADV_QUEUE_GENERAL`) omit unreachable CB/DB metadata flushes, `PS_PARTIAL_FLUSH`,
and `CACHE_FLUSH_AND_INV_TS_EVENT` DRAM polling stalls, and retain shared `GL2`
on GPU-internal buffer barriers while explicitly honoring `HOST_WRITE` (`INV_L2`),
`HOST_READ` (`WB_L2`), and non-MEC `<4 KiB` `PKT3_WRITE_DATA` (`MEM_GRBM`) L2
invalidation. Resource reuse/free still requires proven completion; queue counts
do not imply independent hardware queues. No client may remove a barrier,
CPU/GPU visibility operation or fence because a benchmark was faster.

## Cache and runtime contract

Generic persistent shader and pipeline caches remain disabled by default before
backend initialization, because un-scoped builds share Mesa's base compiler UUID.
`cumulative-compute-gl2-cache` (`profile_scoped_cache_isolation_supported: true`)
adds opt-in Blake3 derivation of both `disk_cache`'s 32-hex `driver_id`
(`"radv-ps5-profile-v1:"`) and `VkPipelineCache`'s 16-byte header UUID
(`"vk-ps5-pc-uuid-v1:"`) whenever a qualified client explicitly sets a non-empty
`RADV_PS5_PROFILE_CACHE_ID` matching its locked compiler/driver profile digest
before Vulkan device initialization. Without `RADV_PS5_PROFILE_CACHE_ID`, caches
must remain disabled. Never reuse an old cache across different compiler/profile
binaries as a performance shortcut. Keep live-pipeline warm timing separate from
process-cold and weight-load time.

Keep test-output filesystem capacity separate from GPU/Direct capacity. The
small LLM fixture saves 33,792,000 bytes per launch plus logs. Permission-denied
native filesystem metadata means unknown capacity. Use permitted read-only
metadata and preserve verified host copies before removing identified closed
test outputs; leave active files, models, settings and rollback artifacts intact.

Use one identified native GPU title, actual owner permits and ordinary OS close.
Uncertain completion retains resources until that close. The exact original
MOSS is restored and numerically admitted before releasing the test console;
freshly restarted weights can remain unloaded. No force-kill, GPU reset,
firmware/registration change, workflow or CI is part of integration.
