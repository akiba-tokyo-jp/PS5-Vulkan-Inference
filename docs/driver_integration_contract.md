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

## Offline ABI 3 runtime candidates

The subsequent [27-candidate PC follow-up](experiments/pc-remaining-work-20261023.md)
is isolated on `pc-next/combined-followup`. Its opt-in compiler experiment and
bounded CPU prototypes do not change the activated client driver. Preserve the
three historical development recipes and select the new recomputation recipe
explicitly; successful PC compilation does not qualify native performance or
an alternative AGC/HIP/CUDA-compatible runtime. All native gates require a
separate authorized task. The current task prohibits every console operation
and CI and keeps persistent caches disabled.

The architecture follow-up is on `review-next/combined-offline-driver`; its
[offline coverage report](experiments/driver-development-offline-coverage-20261023.md)
does not qualify a native release. The explicit recipes in
`driver/mesa/development_profiles.json` use `build_development_profile.py` and
the pristine generic archive. They are distinct from the historical compiler-only
profiles below and are not activated in any client.

The new runtime requires ABI 3, checked worker initialization, shared-fault
callback and checked memory/virtual-range/placed-unmap cleanup. A generic
adapter passing source/object, ELF and strong-symbol gates does not qualify a
preserved application-native adapter. That adapter must be rebuilt against the
matching headers, pass the same capability/provenance gates, and record exact
application relink provenance before any separately authorized native test.
Never preserve an old allocator object while assuming the new cleanup contract.

The two-stage cache identity binds the complete compiled dependency/command set,
explicit profile, capability record and exact adapter identity. Only the verified
generated UUID insertion may differ in stage two. Persistent caches remain
disabled; no serialized cache writer is introduced. General H3 and bounded LICM
are alternative policies, and the required Q05 capacity-bound follow-up cannot
be omitted. Resource visibility, required zeroing and uncertain-fault retention
remain mandatory. See [manual recipes](experiments/offline-development-integration.md).

## Historical compiler-only build-time profiles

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
snapshot correctness check. Resource reuse/free still requires proven completion;
queue counts do not imply independent hardware queues. No client may remove a
barrier, CPU/GPU visibility operation or fence because a benchmark was faster.

## Cache and runtime contract

The current single-member experimental builds require persistent shader and
pipeline caches to be disabled before backend initialization. Fresh cache-enabled
release qualification needs a distinct verified driver/compiler cache identity;
the profile manifest records that it is not established here. Never reuse an
old cache across different compiler/profile binaries as a performance shortcut.
Keep live-pipeline warm timing separate from process-cold and weight-load time.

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
