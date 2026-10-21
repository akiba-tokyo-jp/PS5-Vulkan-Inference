# PS5 driver architecture, hardware and implementation review

Review date: 2026-10-22. Source baseline:
`872cc1264ad8ba5d6b888b092968fa5858a38c58`; Mesa/RADV/NIR/ACO:
`1ba9874f478657ccf6da72ce55f0260164cc0bd0` (Mesa 26.2.0).
This is an English audit of the unofficial downstream derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan), using the
[PS5_Mesa port](https://github.com/mihawk-99/PS5_Mesa) and the attribution in
[UPSTREAM.md](../UPSTREAM.md).

## 1. Decision and current boundary

The upstream driver is a working foundation, not a completed optimization of
every subsystem. The previous small source delta established only a few
mechanisms. It does not establish that architecture, allocation, submission,
synchronization, compilation or capability modeling need no improvement.

This review records **51 identified candidates**, including replacements for
the build, platform, queue and allocator architecture. It records every candidate
identified in this audit, including low-priority, unverified and client-owned
ideas rather than silently discarding them. This is a bounded source audit,
not a claim that every possible optimization has been discovered or all 704
compiled implementation files have been reviewed line by line.

The owner's current prohibition takes precedence over earlier native-test
authorization. **No console connection, health query, native execution, GPU
operation, relink, deployment, driver build or CI was performed for this
review.** The only new executable check used CPU stubs and no driver library.
Persistent shader and pipeline caches remain disabled. The owner permits
replacement-level proposals; this review changes documentation, not runtime
implementation. Future implementation must retain independent branches and
controls. Planned branch names in the JSON do not mean those branches or
implementations already exist.

The [machine-readable inventory](experiments/driver-architecture-review-20261022.json)
contains each candidate, evidence paths/hashes, dependencies, proposed branch,
expected effect, risks, offline checks, adoption and rollback criteria.
The [integration contract](driver_integration_contract.md) remains binding:
the driver must serve image generation, LLMs and other Vulkan clients without
model-name tuning. MOSS speed alone is not the acceptance criterion.

## 2. Hardware comparison and limits of specialization

Sony's original disclosure gives a custom RDNA 2-based GPU, variable frequency
up to 2.23 GHz, approximately 10.3 TFLOPS, and 16 GB GDDR6 at 448 GB/s. These
are peak/system figures, not a title's allocatable memory or sustained compute
rate. The SSD's 5.5 GB/s raw read figure belongs to storage and must not be used
as GPU memory bandwidth. Fixed console hardware permits a narrower validated
policy, but kernels, precision, shapes and memory pressure still vary.
[Sony hardware disclosure](https://blog.playstation.com/archive/2020/03/18/unveiling-new-details-of-playstation-5-hardware-technical-specs/)

| Reference | Published specification or source fact | Design consequence |
| --- | --- | --- |
| Original PS5 | Sony's custom RDNA 2-based system; shared physical pool in this port | Keep a PS5-specific capability and visibility model; do not assume desktop allocation or cache policy |
| Radeon RX 5700 XT | AMD: 40 CUs, 9.75 FP32 TFLOPS, 19.51 FP16 TFLOPS, 8 GB, 448 GB/s | RDNA1-era comparison for shader/memory design, not a replacement PS5 device identity |
| Radeon RX 6800 | AMD: 60 CUs, 16.17 FP32 TFLOPS, 32.33 FP16 TFLOPS, 16 GB, 512 GB/s, 128 MB Infinity Cache | Desktop RDNA2 throughput/cache numbers cannot be copied onto PS5 |
| Pinned PS5 Mesa description | GFX10.3/NAVI21 compiler compatibility plus selected GFX1013 traits; modeled topology includes provisional inputs | Keep established exceptions; separate model constants from measured facts |

Board figures are nominal specifications from
[AMD RX 5700 XT](https://www.amd.com/en/support/downloads/drivers.html/graphics/radeon-rx/radeon-rx-5000-series/amd-radeon-rx-5700-xt.html) and
[AMD RX 6800](https://www.amd.com/en/products/graphics/desktops/radeon/6000-series/amd-radeon-rx-6800.html).
The compiler identity and PS5 exceptions are from
[the pinned winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c#L129).

### Arithmetic and shared-memory constraints

| Facility | PS5 audit disposition | Optimization implication |
| --- | --- | --- |
| FP32, half storage and existing half arithmetic | Established source and retained bounded execution evidence; no fresh measurement | Optimize legal code generation and traffic while retaining required precision |
| Mixed-input `v_fma_mix_f32` | Existing ACO support; H1 already exploits a missed half-select pattern | One F32 FMA result; not packed half accumulation and not a matrix engine |
| Packed half FMA | Source support; requires a distinct numerical contract | Never silently substitute for an F32 accumulator |
| INT8/Q4 storage and unpack | Supported software path; useful compact data | Optimize unpack/scales/load reuse without inferring native dot acceleration |
| Accelerated integer/mixed dots | Current port disables the common acceleration flag; retained upstream negative `v_dot4_u32_u8` evidence | Keep the exclusion; classify other variants individually as unverified |
| BF16/FP8 matrix, MFMA/WMMA | No supported/exposed PS5 path established here | Do not infer RDNA3/4 or CDNA features from a desktop name |
| Wave32/64 and subgroup operations | Existing selection/lowering; required subgroup semantics apply | Shape/resource policy, not a universal wave override |
| LDS | Current exposed per-workgroup limit is 65536 bytes; PS5 bank/layout characterization not established by this review | Tune against the exposed limit and compiler resource usage |
| Timestamp/performance counters | Retained 100 MHz timestamp model; hardware performance counters and stable pstate unsupported in this port | Timestamp period is not timing accuracy, GPU occupancy or DRAM utilization |
| Async compute / copy engines | Logical compute queues serialize through one graphics submission path; independent backend unimplemented | Prove a public backend and overlap before advertising or using it |

AMD's RDNA2 ISA guide describes mixed FMA, Wave32/64 and LDS, but is not console
qualification. In particular its WGP LDS organization must not be reduced to
an unconditional bank-count assumption from a general guide; the exposed
per-workgroup size is a separate limit.
[AMD RDNA2 ISA, document 70648, 2020-11-30](https://docs.amd.com/v/u/en-US/rdna2-shader-instruction-set-architecture),
[AMD occupancy explanation](https://gpuopen.com/learn/occupancy-explained/).
AMD's general performance guide supplies hypotheses about coalescing, LDS,
resource tradeoffs and overlap; its PCIe/dedicated-copy advice needs a different
platform contract on a shared-memory console.
[AMD RDNA performance guide](https://gpuopen.com/learn/rdna-performance-guide/)

The earlier [hardware instruction study](ps5_gpu_hardware_optimization.md)
retains the detailed feature and upstream-negative evidence. No unknown opcode
was executed, no hardware flag was newly enabled, and no topology was measured.

## 3. Historical driver-design lessons

| Reference design | Reusable lesson for this port | What must not be imported blindly |
| --- | --- | --- |
| Linux amdgpu/TTM, documented in Linux 4.20 | Explicit BO ownership, placement, accounting and fence-associated lifetime were already established design concerns | Linux DRM/KFD ioctls, kernel scheduler, page tables, reset, power controls and VRAM/GTT migration do not exist automatically on the native console |
| DRM range allocator and scheduler model | Separate address-range policy from backing memory; distinguish scheduled work from completed work and preserve dependencies | Kernel-only APIs or licensed code without a compatibility/license review; no automatic retry/reset of ambiguous console work |
| Mesa Gallium amdgpu winsys | BO cache/slab reuse has an existing implementation to study; completion/lifetime is part of reclaim | Gallium is not RADV; copying its manager is not evidence it improves this driver |
| Mesa 20.2 and ACO's 2020 development account | NIR, instruction selection, liveness, scheduling, register allocation and hazards are distinct phases; faster compilation and runtime performance are separate goals | Replacing an entire compiler or changing a target family without per-phase evidence |
| PS5 upstream history | Command splitting/copying, kick scheduling, cache actions, address windows, scratch and instruction exclusions reflect retained port observations | Removing a workaround merely because desktop hardware allows a different path |

Sources: [Linux 4.20 amdgpu documentation](https://www.kernel.org/doc/html/v4.20/gpu/amdgpu.html),
[DRM memory, range, fence and scheduler documentation](https://docs.kernel.org/gpu/drm-mm.html),
[pinned amdgpu BO reuse source](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/gallium/winsys/amdgpu/drm/amdgpu_bo.c),
[Mesa 20.2 release notes](https://docs.mesa3d.org/relnotes/20.2.0.html),
[A year of ACO, XDC 2020](https://lpc.events/event/9/contributions/612/attachments/713/1313/xdc2020-a-year-of-aco.pdf),
[attributed PS5 hardware history](HARDWARE_FINDINGS.md).
The recommendation is to reuse design principles and existing compatible Mesa
utilities, not to port Linux kernel machinery into the native runtime.

## 4. Current and proposed architecture

```mermaid
flowchart TD
  Client[Any Vulkan compute client] --> API[RADV API, resources and command recording]
  API --> Compile[SPIR-V to NIR to ACO]
  Compile --> Code[Shader arena and executable code]
  API --> WS[PS5 winsys: BO, command stream, binary sync]
  WS --> Queue[One process-global queue, ring and completion marker]
  Queue --> Adapter[Generic or client-native platform object]
  Adapter --> OS[Existing native Direct memory and AGC services]
  Code --> OS
  Profile[Selected-member profile build] --> Compile
  Profile --> WS
  Profile -. preserves current client object .-> Adapter
```

The static archive integration boundary is central: a generic platform fix can
be absent from a client whose native platform member is intentionally retained.
All affected adapters must be identified and qualified before claiming rollout.
This audit identifies that boundary; it does not claim every adapter was audited.
[Composition source](../driver/mesa/compose_cumulative.py),
[native-member preservation](../driver/mesa/replace_native_winsys.py).

```mermaid
flowchart TD
  Input[Versioned source, toolchain and profile manifest] --> Builder[Dependency-aware full or partial build]
  Builder --> Driver[Shared Vulkan, NIR, ACO and PS5 policy]
  Driver --> Mem[Memory manager: ownership, ranges, bounded reuse]
  Driver --> Submit[Immutable plans and bounded command storage]
  Submit --> State[Ordered queue and explicit fault/completion state]
  State --> Ops[Versioned platform operations contract]
  Mem --> Ops
  Ops --> Existing[Existing supported native services]
  Driver -. optional diagnostics .-> Observe[Structured telemetry and independent fixture corpus]
  Future[Unverified async backend] -. separate future qualification .-> Ops
```

This is a staged replacement design. Retain RADV/NIR/ACO as the common API and
compiler foundation. Replace the downstream build and PS5 policy internals
where evidence supports it. A complete proprietary-API or HIP/CUDA runtime
rewrite is not justified by fixed hardware alone.
[Mesa RADV architecture](https://docs.mesa3d.org/drivers/radv.html).

## 5. Confirmed source findings and CPU-only evidence

### Wait clock mismatch

The generic queue initializes a plain C11 condition. The recorded POSIX C11
implementation uses `pthread_cond_init(..., NULL)` and
`pthread_cond_timedwait`, while PS5 wait-many supplies a monotonic absolute
deadline. POSIX's default condition clock is realtime. This is a source-path
clock mismatch, not a newly measured PS5 fault. Mesa already supplies
`u_cnd_monotonic` and uses it in its timeline implementation; prefer that
compatible utility after checking the actual client link and platform support.
[POSIX condition-clock contract](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_cond_clockwait.html),
[condition implementation](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/c11/impl/threads_posix.c#L76),
[PS5 wait-many](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_sync.c#L116),
[existing monotonic utility](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/util/cnd_monotonic.c#L50).

### Deterministic CPU check, not a GPU benchmark

A local harness extracted `radv_ps5_sync_ready` and
`radv_ps5_sync_wait_many` verbatim from the pinned MIT source and supplied
CPU-only queue/time/lock stubs. Clang compiled it with C11, `-O0`, `-Wall`,
`-Wextra`, `-Werror`; the process linked no GPU or platform library. Selected
results and the extracted-source hash are preserved in the inventory JSON.

| Fixture | Observed control-flow result | Limit |
| --- | --- | --- |
| 16 submitted, incomplete waits, WAIT_ANY, two predicate passes | 32 queue-poll calls | Confirms repeated sampling; not real concurrency or native latency |
| One host-ready wait plus 15 incomplete GPU waits, WAIT_ANY | 15 unnecessary poll calls before success | Confirms no early exit in this path |
| Fake monotonic clock 1 second, pending signal not submitted | Condition deadline 1001000000 ns, one condition call | Confirms the number passed to the condition; the stub does not exercise pthread clocks |

The locally read sync file SHA-256, including checkout line endings, is
`a20bccc47ddc246ca63da15fc6dfa0d5bedcaa60628b3e5f8ccfa81fdbb9dcc9`.
The JSON records the pinned Git-blob hash separately from the checkout hash.
No repaired implementation was run. Findings Q01/Q02 are reproduced control
flow plus source/standard analysis; native applicability still requires linked
implementation provenance and later permission.

### Other concrete review findings

* Q04: three dynarray planning structures are built inside the shared submit
  lock. Q05/Q06 identify allocation/reclaim work on command reset and ring use.
* Q07/Q09: initialization and GPU-state setup failure paths can report or cache
  success without verifying every prerequisite. Q08 records the additional
  process-global fault policy needed around ambiguous multi-part submission;
  RADV's existing device-lost propagation is acknowledged.
* M04: failed unmap does not currently stop range/physical release and accounting
  cleanup. This is a failure-path finding, not an observed corruption report.
* M06: the PS5 heap query supplies the same driver count in two fields that a
  generic APU path sums. Audit the composition before treating reported usage as
  actual independent physical bytes.
* A02: operational Python `assert` checks vanish under `python -O`.
* C10: current profiles share cache identity; this was previously measured and
  is also explained by unchanged identity code. Persistence remains disabled.

None of these findings establishes the cause of a historical console power-off.
That attribution requires evidence not obtained in this prohibited-native review.

## 6. Complete candidate inventory

Priority P0 is a correctness/release prerequisite; P1 is the next shared-driver
engineering work; P2 needs an attributed workload/opportunity; P3 is conditional
research, a low-value current path or another scope. A priority is not evidence
of a measured speedup. Feasibility and difficulty describe proposed engineering,
not a promise that an untested hardware interface works.

### Build and platform architecture

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [A01](#a01-dependency-aware-driver-build-foundation) | Dependency-aware driver build foundation | P1 | high / high |
| [A02](#a02-fail-closed-build-and-composition-checks) | Fail-closed build and composition checks | P0 | high / low |
| [A03](#a03-complete-source-and-toolchain-provenance) | Complete source and toolchain provenance | P1 | high / medium |
| [A04](#a04-versioned-platform-and-allocator-adapter-contract) | Versioned platform and allocator adapter contract | P1 | high / high |
| [A05](#a05-explicit-ps5-capability-and-revision-model) | Explicit PS5 capability and revision model | P1 | high / medium |
| [A06](#a06-maintainable-upstream-and-patch-lifecycle) | Maintainable upstream and patch lifecycle | P2 | high / medium |

#### A01 Dependency-aware driver build foundation

**Layer:** build architecture. **Status:** `proposed`. **Evidence:** [build](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_profile.py), [members](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_members.py), [compose](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/compose_cumulative.py).

**Finding:** The profile wrapper permits two production replacement members, plus an optional diagnostic member; 704 archive members are required for the pinned input. Header dependencies are not rebuilt as a complete closure.

**Change:** Describe source, headers, generated inputs, member occurrences and allowed differences declaratively. Add a complete reproducible build route and derive partial rebuild closure from dependency files. Preserve the exact 704-member check for the current reference; give each new base its own reviewed manifest.

**Effect and uncertainty:** Enables changes across sync, command streams, platform and physical-device identity without ad hoc archive surgery. This is an engineering prerequisite, not a measured inference gain.

**Risks:** Incomplete ABI or header rebuilds; accidental replacement of client-specific platform objects.

**Offline validation:** Host-only miniature archives: duplicate member names, changed header, generated input, unknown base, stale object, and reproducibility checks; do not build or run native artifacts in this review.

**Adopt only if:** All intended dependents change, unrelated member occurrences remain identical, and a clean full build agrees at the declared reproducibility boundary.

**Withdraw/rollback:** Keep the existing selected-member builder and pinned archive as the reference; reject unknown layouts rather than relax validation.

#### A02 Fail-closed build and composition checks

**Layer:** build safety. **Status:** `proposed`. **Evidence:** [build](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_profile.py), [members](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_members.py), [compose](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/compose_cumulative.py), [adapter](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/replace_native_winsys.py).

**Finding:** Input hashes, output containment, member identity, patch path and compiler-return checks use Python assert, which python -O removes.

**Change:** Replace operational guards with explicit checked failures and atomic publication of completed outputs; retain asserts only for programmer-only invariants.

**Effect and uncertainty:** Prevents a malformed or mismatched driver archive from being accepted under optimized Python. No runtime throughput claim.

**Risks:** Changing error behavior or leaving partial artifacts after failure.

**Offline validation:** Run the future guard suite under normal Python and python -O with missing files, wrong hashes, escaping paths, duplicate members and failed compiler stubs.

**Adopt only if:** Both modes reject every invalid fixture before publishing an archive; valid fixture output is unchanged.

**Withdraw/rollback:** Leave current profiles unchanged; quarantine failed output directories.

#### A03 Complete source and toolchain provenance

**Layer:** release architecture. **Status:** `proposed`. **Evidence:** [build](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_profile.py), [members](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_members.py), [adapter](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/replace_native_winsys.py), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md).

**Finding:** Current manifests record Mesa pin, patch/source hashes, commands and archives, but not a complete downstream revision, compiler/SDK/header closure and client-adapter ABI identity.

**Change:** Add versioned manifests covering downstream commit plus dirty patch digest, profile, compiler/linker hashes, public SDK revision, compile database, generated-header hashes and client adapter; distinguish source integration from actual application relink.

**Effect and uncertainty:** Makes cross-client driver changes reproducible and attributable; no inherent GPU gain.

**Risks:** Recording credentials or machine paths in shared manifests; unstable identifiers.

**Offline validation:** Schema validation, deterministic identity tests, source-dirty fixtures and public/private manifest redaction checks.

**Adopt only if:** Two declared-identical inputs yield the same canonical identity; any compiler-relevant input change invalidates it.

**Withdraw/rollback:** Preserve earlier immutable evidence and record a schema transition without rewriting historical receipts.

**Prerequisites:** A01, A02.

#### A04 Versioned platform and allocator adapter contract

**Layer:** platform architecture. **Status:** `proposed`. **Evidence:** [adapter](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/replace_native_winsys.py), [compose](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/compose_cumulative.py), [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md).

**Finding:** Client-native archives can substitute radv_ps5_platform_native.o for the generic platform object. The current composition intentionally preserves that object; changing generic platform.c alone will not necessarily reach a client.

**Change:** Separate a versioned platform operations interface from shared policy for memory ownership, visibility, kick readiness and submit errors. Require adapter capabilities and hashes. Audit each active adapter before consolidation; keep required address contracts.

**Effect and uncertainty:** Makes platform improvements reusable by MOSS, WAI and LLM clients instead of silently bypassed. Removes future divergence; runtime effect depends on each adapter.

**Risks:** ABI drift, allocation ownership, shader address windows, and differing initialization/cache policy.

**Offline validation:** Mock two adapters and check ABI rejection, capability negotiation, ownership and error propagation; inspect link maps without console access.

**Adopt only if:** Generic and client adapters satisfy the same declared contract and preserve client-required mappings.

**Withdraw/rollback:** Version the interface; keep old adapter selection and exact client artifacts available.

**Prerequisites:** A01, A03.

#### A05 Explicit PS5 capability and revision model

**Layer:** hardware abstraction. **Status:** `proposed`. **Evidence:** [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [caps](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/ac_gpu_info.c), [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** The port constructs a NAVI21/GFX10.3-compatible device description and overlays selected GFX1013 traits. Some topology fields are provisional; PC family identity is not a console feature guarantee.

**Change:** Centralize measured traits, modeled values and exclusions in a versioned original-PS5 profile. Generate consistency checks for compiler, API limits and address layout; preserve unknown status and separate future hardware revisions.

**Effect and uncertainty:** Avoids inherited desktop assumptions and makes targeted specialization auditable; does not add instructions or units.

**Risks:** An over-broad capability bit can select unsafe code throughout RADV/ACO.

**Offline validation:** Capability dependency tests, shader-disassembly snapshots and source checks against retained upstream negative observations.

**Adopt only if:** Every exposed feature has a stated evidence class, and all established exclusions remain enforced.

**Withdraw/rollback:** Select the previous profile; never silently promote an unverified feature.

#### A06 Maintainable upstream and patch lifecycle

**Layer:** source maintenance. **Status:** `proposed`. **Evidence:** [members](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_members.py), [half](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-combine-half-select-late-licm.patch), [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json).

**Finding:** The repository maintains source patches over a single Mesa pin. Most early ai-* branches were plans, not implemented driver changes.

**Change:** Keep one independent implementation branch per mechanism, explicit prerequisite edges and source tests. Periodically compare relevant upstream changes and backport selectively; maintain full source ownership and license notices.

**Effect and uncertainty:** Reduces integration fragility and prevents a planning branch from being counted as completed optimization.

**Risks:** Wholesale Mesa updates can invalidate PS5 workarounds and historic comparisons.

**Offline validation:** Patch-application checks against the exact pin, dependency graph checks, and review of upstream changes by touched subsystem.

**Adopt only if:** A candidate has code, a reproducible control, and separate source/offline/native acceptance fields.

**Withdraw/rollback:** Keep pinned source and published baseline tags; no history rewrite.

**Prerequisites:** A01, A03.

### Queue and synchronization

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [Q01](#q01-monotonic-condition-variable-deadlines) | Monotonic condition-variable deadlines | P0 | high / medium |
| [Q02](#q02-one-completion-sample-per-wait-scan) | One completion sample per wait scan | P1 | high / medium |
| [Q03](#q03-deadline-aware-adaptive-wait-policy) | Deadline-aware adaptive wait policy | P2 | high / medium |
| [Q04](#q04-immutable-submission-plans-outside-the-queue-lock) | Immutable submission plans outside the queue lock | P1 | high / high |
| [Q05](#q05-bounded-command-stream-chunk-reuse) | Bounded command-stream chunk reuse | P2 | high / medium |
| [Q06](#q06-submission-ring-retirement-and-oversized-buffer-reuse) | Submission-ring retirement and oversized-buffer reuse | P2 | medium / high |
| [Q07](#q07-reliable-kick-worker-initialization-and-lifecycle) | Reliable kick-worker initialization and lifecycle | P0 | high / medium |
| [Q08](#q08-explicit-queue-submission-and-fault-state-machine) | Explicit queue submission and fault state machine | P0 | medium / high |
| [Q09](#q09-transactional-shared-gpu-state-programming) | Transactional shared GPU-state programming | P0 | high / medium |
| [Q10](#q10-timeline-and-wait-before-signal-scheduling-foundation) | Timeline and wait-before-signal scheduling foundation | P3 | medium / high |
| [Q11](#q11-real-asynchronous-compute-backend) | Real asynchronous compute backend | P3 | unverified / high |
| [Q12](#q12-sequence-locking-and-shared-resource-lifetime-proof) | Sequence, locking and shared-resource lifetime proof | P1 | high / high |

#### Q01 Monotonic condition-variable deadlines

**Layer:** synchronization. **Status:** `source_issue_and_cpu_control_flow_evidence`. **Evidence:** [sync](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_sync.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [threads](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/c11/impl/threads_posix.c), [monotonic](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/util/cnd_monotonic.c), [timeline](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/vulkan/runtime/vk_sync_timeline.c).

**Finding:** wait_many forms an absolute timeout from os_time_get_nano, while the generic queue uses cnd_init. The recorded POSIX implementation initializes pthread conditions with default attributes, whose timeout clock is realtime. The two clock domains differ.

**Change:** Use Mesa u_cnd_monotonic consistently for queue waits, or a verified equivalent in the platform contract; check initialization and wait errors. Confirm actual linked client threading implementation before asserting native impact.

**Effect and uncertainty:** Eliminates an invalid timed-wait deadline and possible rapid retry/CPU consumption. Native incidence and latency improvement remain unmeasured.

**Risks:** Platform support for pthread_condattr_setclock, lost wakeups, and timeout semantics.

**Offline validation:** CPU-only fixtures for finite/zero/infinite waits, spurious wakeups, signal-before-wait and clock jumps. Existing extracted-function stub records the monotonic numeric deadline; it does not exercise real pthread timing.

**Adopt only if:** Predicate and condition use the same clock; bounded timeout tests pass and initialization fails cleanly.

**Withdraw/rollback:** Retain old profile for comparison; never fall back silently to the wrong clock.

**Prerequisites:** A01.

#### Q02 One completion sample per wait scan

**Layer:** synchronization. **Status:** `source_issue_and_cpu_control_flow_evidence`. **Evidence:** [sync](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_sync.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [idle](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-skip-idle-marker-poll.patch), [snapshot](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-validate-completion-snapshot.patch).

**Finding:** sync_ready polls the same queue once per pending GPU sequence, and wait_many continues scanning WAIT_ANY even after a host-ready object. The idle fast path does not remove this repeated busy sampling.

**Change:** Take one valid completion snapshot per predicate pass; reuse it across sequence comparisons and return early for a satisfied WAIT_ANY. Preserve lock ordering and the existing submitted/marker snapshot correctness fix.

**Effect and uncertainty:** For N pending waits a busy pass can need one marker poll instead of N. CPU-only fixture observed 32 polls across two passes for 16 waits, and 15 unnecessary polls with one host-ready WAIT_ANY. These counts are not GPU or application speedups.

**Risks:** Missed signals, racing reset/move, and incorrect low-32-bit sequence expansion.

**Offline validation:** Extracted-function control-flow fixtures plus future host interleaving tests for WAIT_ANY/ALL/PENDING, reset, move, mixed host/GPU and zero wait count.

**Adopt only if:** No outcome changes; at most one required marker sample per scan and no poll for an immediately sufficient host state.

**Withdraw/rollback:** Disable batching independently while retaining Q01 and snapshot correctness.

**Prerequisites:** Q01.

#### Q03 Deadline-aware adaptive wait policy

**Layer:** synchronization. **Status:** `proposed`. **Evidence:** [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [sync](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_sync.c).

**Finding:** The current source spins for 1.5 ms, then sleeps 1 ms; all-pending WAIT_ANY sleeps 100 us. Sleep durations are fixed rather than clamped to the remaining deadline.

**Change:** Use bounded spin/backoff informed by observed completion intervals, clamp sleep to remaining time, and retain the 10-second progress watchdog and precise timeout meanings.

**Effect and uncertainty:** Can reduce CPU consumption or wake latency depending on dispatch duration. Faster waits and lower CPU use are competing objectives; no fixed speedup is claimed.

**Risks:** Decode tail latency, scheduler noise and busy-loop CPU power.

**Offline validation:** Fake-clock boundary and overflow tests; future host concurrency tests with configurable completion schedules.

**Adopt only if:** No deadline overshoot introduced by the chosen sleep budget; later native tests must pass predeclared latency and CPU-use bounds.

**Withdraw/rollback:** Keep fixed policy as a selectable control; freeze adaptive state on errors.

**Prerequisites:** Q01, Q02.

#### Q04 Immutable submission plans outside the queue lock

**Layer:** command submission. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [queue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.h).

**Finding:** cs_submit constructs pieces, units and starts dynarrays while holding the process-wide submit lock, then copies command words into the ring.

**Change:** Build immutable stream metadata at finalize or in a generation-keyed preparation step, reserve bounded scratch capacity, and leave sequence assignment, ring claim, required copy and ordered submission inside the critical section.

**Effect and uncertainty:** Removes repeated metadata allocation/planning and reduces lock hold time in short or multi-thread submissions. Actual byte copying remains required by the working PS5 path.

**Risks:** Stale plans after reset or secondary changes; split/preamble semantics and out-of-memory handling.

**Offline validation:** Pure host packet-boundary planner with empty, secondary, postamble, exact-limit, multi-part and failure fixtures; compare output word-for-word with the old planner.

**Adopt only if:** Identical packet order and completion placement; no steady-state metadata allocations for repeated plans after warmup.

**Withdraw/rollback:** Use the old planner behind an independent switch; invalidate all cached metadata on generation change.

**Prerequisites:** A01.

#### Q05 Bounded command-stream chunk reuse

**Layer:** command recording. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c).

**Finding:** Command streams begin at 20K dwords and may grow to 256K-dword chunks; reset frees the extra chunks.

**Change:** Retain a capped high-water chunk pool per command pool or stream with explicit trim and allocation-failure behavior.

**Effect and uncertainty:** Reduces host allocation churn for recurring command recording. Reused command buffers that never grow may gain nothing.

**Risks:** Retained memory, stale content and invalid reuse while work is in flight.

**Offline validation:** Record/reset/trim/secondary lifecycle models with allocator failure injection and bounds checking.

**Adopt only if:** No growth in retained bytes after stable workload warmup, exact emitted output, and correct trim semantics.

**Withdraw/rollback:** Return to free-on-reset without changing Vulkan-visible lifetime rules.

**Prerequisites:** A01.

#### Q06 Submission-ring retirement and oversized-buffer reuse

**Layer:** command memory. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [queue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.h), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c).

**Finding:** The ring is 16 MiB with 4096 in-flight records. A claim above half the ring receives a dedicated Direct allocation; overlap checks walk in-flight records and retirement occurs under the submit lock.

**Change:** Instrument claim/overlap cost first. Consider completed-sequence-indexed FIFO range accounting, bounded dedicated-buffer reuse and deferred frees outside the critical section, with explicit retained ownership until completion.

**Effect and uncertainty:** Can reduce Direct allocation and host bookkeeping for large/repeated submissions; current linear scan is bounded and may already be cheap.

**Risks:** Ring overlap, wraparound, reclaim races and unbounded pool growth.

**Offline validation:** Host ring reference model covering wrap, saturation, dedicated claims, partial failures and out-of-order CPU observers.

**Adopt only if:** No range is reused before proven completion; lower bookkeeping work on the target fixture with bounded memory.

**Withdraw/rollback:** Retain original ring algorithm and constants unless a separate measured change justifies them.

**Prerequisites:** Q04, A04.

#### Q07 Reliable kick-worker initialization and lifecycle

**Layer:** platform submission. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** Kick initialization ignores mutex/condition failures and detaches a thread only if creation succeeds. A failed thrd_create leaves no worker, while later submissions can still return success. Queue synchronization initialization also ignores return codes.

**Change:** Publish explicit ready/failed state, propagate errors, and define process-lifetime or stop/join ownership. A synchronous suspend fallback is eligible only after its public API contract is verified.

**Effect and uncertainty:** Avoids reporting successful wake scheduling when initialization failed; improves diagnosability rather than established throughput.

**Risks:** Initialization order, late callbacks and shutdown while GPU work remains outstanding.

**Offline validation:** CPU adapter stubs fail each initialization stage and verify cleanup, publication order and no use of uninitialized locks.

**Adopt only if:** Every path has a valid worker or an explicit failure; no ambiguous automatic GPU retry.

**Withdraw/rollback:** Retain required kick behavior; keep resources until ordinary OS close if completion is uncertain.

**Prerequisites:** A04, A02.

#### Q08 Explicit queue submission and fault state machine

**Layer:** queue architecture. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [queue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.h), [rqueue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_queue.c).

**Finding:** submitted_seq is published before a multi-part AGC submission loop completes. Partial failure can leave claims and completion uncertainty. RADV already propagates submit failure as device lost; the additional concern is the process-global queue shared by multiple VkDevices.

**Change:** Specify prepared, published, accepted/ambiguous, completed and faulted states. Latch a shared fault, reject new work consistently and retain possibly referenced memory until normal OS close. Do not roll back sequence numbers or replay uncertain work.

**Effect and uncertainty:** Makes failure behavior coherent across devices and permits safer refactoring. No claim that this caused an earlier console power-off.

**Risks:** Premature free, double submission and divergence between per-device and process-global error state.

**Offline validation:** Stub failure at each submission part, concurrent contexts and wait paths; check that no ambiguous resource is reclaimed.

**Adopt only if:** All observers see consistent failure and no new submission/reuse occurs after an ambiguous shared fault.

**Withdraw/rollback:** Keep the working success path; on uncertainty preserve the resource graph and rely on ordinary OS close.

**Prerequisites:** Q07, A04.

#### Q09 Transactional shared GPU-state programming

**Layer:** submission correctness. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c).

**Finding:** Tessellation ring setup ignores the preceding wait result, logs setter failure but still updates cached ring state; the off-chip parameter flag is set even if its setter fails. These are graphics compatibility paths rather than a proven AI bottleneck.

**Change:** Check the prerequisite completion and setter result, publish cached state only on success, and propagate a consistent failure without submitting dependent commands.

**Effect and uncertainty:** Prevents cached software state from claiming hardware setup that failed. Normal inference may not touch these paths.

**Risks:** Graphics regressions, lock unwinding and partial native state updates.

**Offline validation:** Host setter/wait failure stubs and cached-state transition assertions.

**Adopt only if:** Failed programming never marks the state ready or permits dependent submission.

**Withdraw/rollback:** Keep native register values and working setup sequence unchanged; revert only the independent error-handling candidate.

**Prerequisites:** Q08.

#### Q10 Timeline and wait-before-signal scheduling foundation

**Layer:** synchronization architecture. **Status:** `proposed`. **Evidence:** [sync](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_sync.c), [timeline](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/vulkan/runtime/vk_sync_timeline.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** Timeline semaphores are already implemented by Mesa over the binary PS5 sync type with threaded submission; they are not missing. Signals before GPU completion are represented by queue sequences.

**Change:** Measure wrapper allocation and host scheduling before considering a direct sequence-backed timeline type or shared completion service. Keep wait-before-signal behavior, forward progress and device isolation explicit.

**Effect and uncertainty:** May reduce host wrapper overhead for semaphore-heavy clients; no demonstrated current bottleneck.

**Risks:** Timeline ordering, reset/move lifetime and deadlocks across submitting threads.

**Offline validation:** Host semantic model and Vulkan sync test-case selection; no native execution while prohibited.

**Adopt only if:** Full timeline semantics and lower host work on representative independent fixtures; otherwise keep the existing wrapper.

**Withdraw/rollback:** Retain the existing Mesa timeline implementation as the default control.

**Prerequisites:** Q01, Q08.

#### Q11 Real asynchronous compute backend

**Layer:** queue backend redesign. **Status:** `proposed`. **Evidence:** [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** Four compute queues are advertised on the graphics path but serialize through one AGC DCB queue. A queue count does not establish hardware overlap.

**Change:** Keep the current serialized backend. Separately establish public compute-queue creation, packet/descriptor, synchronization, address and lifecycle contracts before building an optional native async backend.

**Effect and uncertainty:** Potential overlap exists only for complementary work; saturated compute kernels may gain nothing or contend for bandwidth.

**Risks:** Unsupported public API, concurrent engine hazards and client-visible queue-family semantics.

**Offline validation:** Public header/symbol contract inventory and host multi-queue dependency model only; no experimental packet execution.

**Adopt only if:** Later authorized tests must demonstrate genuine overlap and cross-queue visibility with bounded benefit; otherwise do not expose a new backend.

**Withdraw/rollback:** Select the one-queue backend; never reinterpret existing logical queues as proven independent engines.

**Prerequisites:** A04, Q08, T02.

#### Q12 Sequence, locking and shared-resource lifetime proof

**Layer:** queue correctness. **Status:** `proposed`. **Evidence:** [snapshot](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-validate-completion-snapshot.patch), [idle](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-skip-idle-marker-poll.patch), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [queue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.h).

**Finding:** Completion expands a low-32-bit marker to a 64-bit sequence and shares global ring/marker state. A snapshot race fix already exists, so old unpatched polling must not be treated as the current control.

**Change:** Document invariants and lock order, test wrap and stale observations, define outstanding-sequence bounds, and audit multi-device destruction and helper-packet ownership without force-reset recovery.

**Effect and uncertainty:** Provides a correctness foundation for reducing locks/polls and redesigning queues; not an additional measured fast path.

**Risks:** Rare wrap races, use-after-free and faulted shared state.

**Offline validation:** Host deterministic interleaving and randomized reference-model tests near 2^32 boundaries, idle races and resource retirement.

**Adopt only if:** Completion never exceeds a valid submitted snapshot, never regresses, and resources retire only after valid completion.

**Withdraw/rollback:** Retain existing snapshot patch and conservative resource retention; reject an optimization that breaks any invariant.

**Prerequisites:** Q08.

### Memory management

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [M01](#m01-faster-virtual-range-allocator) | Faster virtual-range allocator | P1 | high / medium |
| [M02](#m02-bounded-direct-memory-reuse-and-small-allocation-arenas) | Bounded Direct-memory reuse and small-allocation arenas | P2 | medium / high |
| [M03](#m03-per-bo-completion-tracking-where-it-is-used) | Per-BO completion tracking where it is used | P3 | medium / high |
| [M04](#m04-transactional-unmapfree-and-quarantine) | Transactional unmap/free and quarantine | P0 | high / high |
| [M05](#m05-checked-sizes-alignments-and-submission-counts) | Checked sizes, alignments and submission counts | P0 | high / medium |
| [M06](#m06-unified-pool-heap-budget-accounting) | Unified-pool heap-budget accounting | P1 | high / medium |
| [M07](#m07-sparse-binding-range-coalescing) | Sparse-binding range coalescing | P3 | medium / high |
| [M08](#m08-imported-and-placed-mapping-ownership-contract) | Imported and placed mapping ownership contract | P2 | high / medium |

#### M01 Faster virtual-range allocator

**Layer:** memory allocator. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c).

**Finding:** Granule first-fit search, free checks and marking iterate one bit at a time. Replay allocation also scans from the top. A 256 GiB virtual region at 2 MiB granularity has 131072 entries; it is not 256 GiB of physical RAM.

**Change:** First try whole-word skips/masks and a next-fit hint while preserving exact replay placement. If fragmentation traces justify it, replace the search with free-run summaries or a balanced range allocator supporting low/high/exact placement.

**Effect and uncertainty:** Reduces allocator metadata work in dense or fragmented maps. A 64-bit bitmap is not evidence of a 64x whole-application improvement.

**Risks:** Alignment, fragmentation, replay determinism and integer overflow.

**Offline validation:** Randomized host allocation/free/replay sequences against a bit-level oracle, boundary alignments and exhausted ranges; record probes per operation.

**Adopt only if:** Identical legal allocation semantics with lower worst-case search work on declared traces and bounded metadata.

**Withdraw/rollback:** Keep the bit-level reference allocator and replay/address invariants.

**Prerequisites:** A04.

#### M02 Bounded Direct-memory reuse and small-allocation arenas

**Layer:** physical-memory management. **Status:** `proposed`. **Evidence:** [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [descriptor](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_descriptor_set.c), [gallium_bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/gallium/winsys/amdgpu/drm/amdgpu_bo.c).

**Finding:** Ordinary PS5 BO creation allocates/maps Direct memory per BO. RADV already has shader arenas and descriptor pools; the Gallium amdgpu winsys also demonstrates cached/slab BO handling, but it is not this Vulkan implementation.

**Change:** Add reuse only for compatible internal allocation classes, with completion-aware retirement, a memory cap and pressure trimming. Consider suballocation for small internal buffers after measuring existing arena coverage; keep externally visible VkDeviceMemory and special allocations separate.

**Effect and uncertainty:** Can reduce OS allocation/map calls and physical fragmentation; long-lived preallocated models may show little steady-state gain.

**Risks:** Address stability, ZERO/GTT initialization, sparse/imported/placed/replay memory and retained capacity.

**Offline validation:** Allocator stubs, class-partition checks, retirement oracle, pressure/trim and zeroing tests.

**Adopt only if:** Fewer physical allocation calls on churn fixtures without increasing declared peak/retained budget or violating public memory semantics.

**Withdraw/rollback:** Turn off reuse per allocation class and drain only completed cached blocks.

**Prerequisites:** A04, M01, Q12.

#### M03 Per-BO completion tracking where it is used

**Layer:** memory synchronization. **Status:** `proposed`. **Evidence:** [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [trace](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/layers/radv_utrace_layer.c).

**Finding:** buffer_wait_for_idle waits for the latest global queue sequence; cs_add_buffer has no residency work. The inspected normal-tree call site for this BO wait is the tracing layer, so a hot inference bottleneck is not established.

**Change:** Only if an actual consumer needs it, track BO last-use sequences or tracing-specific dependencies. Do not add universal per-BO tracking overhead merely to replace this infrequent call.

**Effect and uncertainty:** Can avoid unrelated waits in diagnostic or future allocation reuse paths; current model-speed benefit is unproven.

**Risks:** Per-submit tracking cost, secondary command buffers and incomplete lifetime tracking.

**Offline validation:** Source call-site inventory and host last-use oracle before implementation.

**Adopt only if:** A real call path and lower end-to-end host work justify tracking; otherwise retain global waiting.

**Withdraw/rollback:** Remove optional tracking and restore the global completion bound.

**Prerequisites:** Q12, M02.

#### M04 Transactional unmap/free and quarantine

**Layer:** memory correctness. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c).

**Finding:** memory_free logs failed unmap but still releases granules and physical memory and clears the handle; BO accounting is decremented before cleanup. Placed unmap helpers also cannot report failure to their callers.

**Change:** Return cleanup status internally, quarantine failed mappings with ownership intact, update accounting transactionally and keep a bounded fault record. Define process-exit ownership for unrecoverable mappings.

**Effect and uncertainty:** Prevents metadata from reporting reusable or freed resources after unsuccessful cleanup; no observed console corruption is asserted.

**Risks:** Leaks under failure, double frees and reuse of still-mapped physical memory.

**Offline validation:** CPU mapping stubs fail unmap/release/reserve stages and verify ownership, accounting and no reuse.

**Adopt only if:** No resource can be both quarantined/live and free; reporting reflects retained ownership.

**Withdraw/rollback:** Keep uncertain mappings until normal OS close; do not attempt speculative release retries.

**Prerequisites:** A04, Q08.

#### M05 Checked sizes, alignments and submission counts

**Layer:** memory and command validation. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c).

**Finding:** Allocation sizes are rounded and some granule counts are narrowed to uint32_t; command word totals also use uint32_t additions. This is an arithmetic-boundary audit candidate, not proof a valid current request overflows.

**Change:** Use checked add/multiply/round-up before narrowing or OS allocation; reject unsupported sizes and alignments early and consistently.

**Effect and uncertainty:** Prevents wrap-dependent underallocation and malformed planning paths, with negligible expected valid-path cost.

**Risks:** Changing Vulkan error selection or rejecting a formerly accepted legal boundary.

**Offline validation:** Host boundary/property tests around UINT32_MAX, UINT64_MAX, maximum VA, maximum submission and alignment limits.

**Adopt only if:** Every accepted size is representable through all derived calculations; invalid requests fail before mutation.

**Withdraw/rollback:** Preserve documented valid ranges and control errors; keep each subsystem change independent.

#### M06 Unified-pool heap-budget accounting

**Layer:** memory reporting. **Status:** `proposed`. **Evidence:** [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [memory](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_device_memory.c).

**Finding:** The PS5 query assigns the same driver byte count to allocated_vram and allocated_vram_vis, while generic APU budget code sums them. That composition can count one underlying allocation twice. Generic APU reporting also divides one pool into logical GTT/VRAM heaps.

**Change:** Define non-overlapping internal accounting and one physical-pool budget model; test the existing two-heap and optional unified-heap policies before changing advertised heap structure. Treat unavailable capacity queries as unknown.

**Effect and uncertainty:** More accurate capacity/pressure signals can prevent unnecessary offload or OOM decisions. Reporting fixes do not increase physical RAM.

**Risks:** Application memory-type selection and budget compatibility; imported or quarantined allocations.

**Offline validation:** Pure host budget fixtures with known pool, available, driver, GTT/VRAM, imported and quarantined bytes; explicitly test the D+D composition.

**Adopt only if:** Each physical byte is counted once in physical usage and each logical report obeys its documented budget relationship.

**Withdraw/rollback:** Keep heap layout stable for the first accounting fix; change layout only as a separate profile.

**Prerequisites:** M04.

#### M07 Sparse-binding range coalescing

**Layer:** virtual memory. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** Sparse resources already reserve virtual ranges and map/unmap at bind time; PRT residency bits are not available. They must not be presented as a missing implementation or a proven paged-KV acceleration path.

**Change:** After identifying a real sparse client, coalesce adjacent compatible binds and preserve wait-before-bind semantics and shared-zero behavior. Add rollback for partial CPU mapping changes.

**Effect and uncertainty:** May reduce OS mapping calls for contiguous updates; no benefit established for current nonsparse clients.

**Risks:** Alias permissions, zero semantics, replay addresses and partial mapping failure.

**Offline validation:** Host virtual-map oracle with adjacent/gapped/overlapping binds and stage failure injection.

**Adopt only if:** Identical binding map and visibility ordering with fewer calls for the targeted sparse pattern.

**Withdraw/rollback:** Keep per-bind mapping and current non-PRT feature restrictions.

**Prerequisites:** M04, M05.

#### M08 Imported and placed mapping ownership contract

**Layer:** memory API boundary. **Status:** `proposed`. **Evidence:** [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h).

**Finding:** Imported pointers gain GPU permissions via Mprotect; placed mappings create CPU aliases while the GPU keeps the original VA. These are distinct from owned Direct allocations.

**Change:** Record ownership, alias permissions, alignment, cleanup result and required visibility per mapping class. Preserve owner memory on import failure/destroy and verify alias teardown independently.

**Effect and uncertainty:** Enables safe pooling and zero-copy evaluation without confusing shared memory with automatic visibility.

**Risks:** Permission changes, stale aliases and accidental release of application-owned memory.

**Offline validation:** CPU contract stubs for import, map-at, reserve-on-unmap, failure and destroy paths.

**Adopt only if:** Each class has one explicit lifetime and visibility contract; no imported physical ownership is transferred implicitly.

**Withdraw/rollback:** Use existing allocation classes and mapping behavior until the new contract is proven.

**Prerequisites:** A04, M04.

### Transfers and cache visibility

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [T01](#t01-ps5-specific-copyfill-routing-thresholds) | PS5-specific copy/fill routing thresholds | P2 | high / medium |
| [T02](#t02-explicit-cpugpu-visibility-matrix-and-range-batching) | Explicit CPU/GPU visibility matrix and range batching | P1 | medium / high |
| [T03](#t03-required-zero-initialization-without-redundant-work) | Required zero-initialization without redundant work | P2 | medium / high |
| [T04](#t04-barrier-and-cache-action-audit-with-semantic-attribution) | Barrier and cache-action audit with semantic attribution | P2 | medium / high |

#### T01 PS5-specific copy/fill routing thresholds

**Layer:** transfer policy. **Status:** `proposed`. **Evidence:** [meta](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/meta/radv_meta_buffer.c), [constants](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_constants.h), [dma](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_cp_dma.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** RADV uses a 4096-byte compute buffer-op threshold and 1024-byte update threshold. The slow-PCIe dGPU preference is already bypassed on PS5 because has_dedicated_vram is false.

**Change:** Compare existing compute, CP-DMA and inline-update routes by size/alignment/flags; specialize only a measured crossover table for this profile. Do not treat CP-DMA as an independent SDMA queue.

**Effect and uncertainty:** Can reduce small-transfer overhead or improve large-copy throughput. Fixing an inactive desktop PCIe branch would have no effect.

**Risks:** Sparse, overlap and cache-domain constraints; extra pipeline compilation.

**Offline validation:** Source route/flag matrix and host command-encoding comparison; later authorized bandwidth/latency sweeps are required.

**Adopt only if:** Same transfer contents and semantics, improved declared size cohorts without material regressions elsewhere.

**Withdraw/rollback:** Restore current thresholds and generic route selection.

**Prerequisites:** A05, T02.

#### T02 Explicit CPU/GPU visibility matrix and range batching

**Layer:** cache coherency. **Status:** `proposed`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** cpu_flush performs range CLFLUSHOPT with surrounding MFENCE. Command submission, completion markers and zero initialization use it; completion packets also request GPU cache actions. UMA does not remove these obligations.

**Change:** Document producer/consumer, mapping type, dirty range and ordering for every operation. Batch adjacent proven-dirty command ranges only after evidence; keep marker invalidation and required release visibility. Make generic and native adapters agree.

**Effect and uncertainty:** May reduce cache-line and fence overhead if redundant operations are established. No cache removal or bandwidth gain is qualified now.

**Risks:** Stale commands/readback, ordering races and adapter-specific coherence differences.

**Offline validation:** Host call-range oracle and source ordering audit; future authorized producer/consumer visibility fixtures, never a blanket flush-disable trial.

**Adopt only if:** Every ownership transition retains a proof of visibility; fewer operations only for demonstrated redundant ranges.

**Withdraw/rollback:** Retain current conservative cache sequence as a selectable control.

**Prerequisites:** A04, Q12.

#### T03 Required zero-initialization without redundant work

**Layer:** allocation initialization. **Status:** `proposed`. **Evidence:** [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c).

**Finding:** GTT or ZERO_VRAM BOs are explicitly cleared and flushed because stale contents previously broke event status. Skipping zeroing is not a valid fixed-hardware shortcut.

**Change:** Track clean state only for safely retired internal cached blocks, or compare an ordered GPU clear for large compatible allocations. Never return logically zero memory before initialization completion.

**Effect and uncertainty:** Could avoid re-clearing known-clean blocks or move large clears off the CPU; may add queue synchronization instead.

**Risks:** Information leakage, stale events and first-use races.

**Offline validation:** Host dirty/clean state machine and failure injection; later authorized zero-readback tests across reuse and sizes.

**Adopt only if:** Every required byte is initialized before first legal access and total initialization cost decreases for a real allocation class.

**Withdraw/rollback:** Restore unconditional required memset/flush and discard any unproven clean-state metadata.

**Prerequisites:** M02, T02.

#### T04 Barrier and cache-action audit with semantic attribution

**Layer:** driver synchronization. **Status:** `proposed`. **Evidence:** [dma](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_cp_dma.c), [meta](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/meta/radv_meta_buffer.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [rqueue](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_queue.c).

**Finding:** Barriers span RADV resource transitions, copy helpers, postambles and completion. No complete workload trace currently proves which actions are redundant.

**Change:** Attribute emitted cache/wait actions to Vulkan dependencies and PS5 requirements, then remove or merge only identical implied actions within a verified boundary. Do not fuse application graphs in the driver.

**Effect and uncertainty:** Potentially reduces pipeline stalls in barrier-heavy clients; theoretical only until packet traces and dependency proof exist.

**Risks:** Subtle read/write, queue-family, image-layout and aliasing errors.

**Offline validation:** Host packet/dependency snapshots for read-after-write, write-after-read, host visibility and multi-part boundaries.

**Adopt only if:** All dependency tests retain required ordering and later native standalone cohorts show useful benefit.

**Withdraw/rollback:** Restore conservative emission per action; keep application barriers intact.

**Prerequisites:** T02, Q12.

### Compiler, ISA and pipeline cache

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [C01](#c01-extend-proven-half-input-conversion-folding) | Extend proven half-input conversion folding | P2 | high / medium |
| [C02](#c02-pass-placement-and-bounded-invariant-motion) | Pass placement and bounded invariant motion | P2 | high / medium |
| [C03](#c03-ps5-aware-aco-scheduling-cost-policy) | PS5-aware ACO scheduling cost policy | P2 | medium / high |
| [C04](#c04-per-shader-wave-and-cuwgp-decisions) | Per-shader wave and CU/WGP decisions | P2 | medium / high |
| [C05](#c05-legal-vector-load-and-store-formation) | Legal vector-load and store formation | P2 | high / high |
| [C06](#c06-quantized-unpack-and-scale-instruction-combining) | Quantized unpack and scale instruction combining | P2 | medium / high |
| [C07](#c07-uniform-address-and-scalar-memory-selection) | Uniform address and scalar-memory selection | P2 | medium / high |
| [C08](#c08-subgroup-lowering-and-lds-aware-lane-operations) | Subgroup lowering and LDS-aware lane operations | P2 | medium / high |
| [C09](#c09-scratch-and-register-pressure-reduction) | Scratch and register-pressure reduction | P2 | medium / high |
| [C10](#c10-profile-derived-shader-and-pipeline-cache-identity) | Profile-derived shader and pipeline cache identity | P0 | high / high |
| [C11](#c11-qualified-persistent-cache-and-compile-concurrency) | Qualified persistent cache and compile concurrency | P2 | medium / high |
| [C12](#c12-instruction-by-instruction-ps5-capability-research) | Instruction-by-instruction PS5 capability research | P3 | unverified / high |

#### C01 Extend proven half-input conversion folding

**Layer:** NIR compiler. **Status:** `proposed`. **Evidence:** [half](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-combine-half-select-late-licm.patch), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [optimizer](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp), [instruction](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/instruction_selection/aco_select_nir_alu.cpp).

**Finding:** H1 already handles a guarded scalar half-select before F32 widening. ACO already supports mixed-input FMA; wider/vector or alternative half patterns are not automatically covered.

**Change:** Use a model-independent shader corpus to find missed half packing/select/conversion patterns, extend one proven rule at a time and retain FP32 accumulation and float controls.

**Effect and uncertainty:** Can reduce conversions or move instructions for affected shaders only. Existing H1 measurements do not predict an incremental gain.

**Risks:** Rounding, denormals, NaN, signed zero, contraction and register pressure.

**Offline validation:** NIR equivalence/unit fixtures and ISA/register-count comparison; keep explicit strict and relaxed control modes.

**Adopt only if:** A specific missed pattern has fewer useful-path instructions without precision or resource regressions; later native numeric qualification required.

**Withdraw/rollback:** Disable the new rule independently; retain the accepted H1 scope.

**Prerequisites:** A01, A03.

#### C02 Pass placement and bounded invariant motion

**Layer:** NIR pass architecture. **Status:** `proposed`. **Evidence:** [half](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/patches/0001-ps5-combine-half-select-late-licm.patch), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c).

**Finding:** H3 adds LICM to a general late-algebraic helper with multiple call paths. The source does not establish that every invocation is beneficial.

**Change:** Record per-stage invocation and pass progress, test idempotence and phase interaction, and restrict new invariant/address motion to safe semantics and demonstrated missed cases.

**Effect and uncertainty:** Can reduce compiler work or repeated address arithmetic; over-hoisting can instead increase live ranges and spills.

**Risks:** Speculative memory access, volatile operations and excessive VGPR lifetimes.

**Offline validation:** Loop/control-flow corpus, instruction counts, compile-time measurements and register demand before/after each phase.

**Adopt only if:** Equivalent IR and bounded compile-time/resource cost with a specific beneficial transformation.

**Withdraw/rollback:** Keep the prior H3 implementation as the independent control.

**Prerequisites:** A01, A03.

#### C03 PS5-aware ACO scheduling cost policy

**Layer:** ACO scheduler. **Status:** `proposed`. **Evidence:** [scheduler](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_scheduler.cpp), [caps](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/ac_gpu_info.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** ACO scheduling already uses register demand, occupancy targets and memory instruction classes. It is not a scheduler-free baseline.

**Change:** Compare PS5-profile resource limits and instruction classes against a fixed corpus, then tune one scheduling heuristic only when a reproducible wait/live-range problem is visible.

**Effect and uncertainty:** Potential latency hiding or reduced spills; increasing occupancy alone is not a speedup and can hurt instruction locality.

**Risks:** Broad shader regressions and undocumented console hazards.

**Offline validation:** ACO tests, disassembly, wait-state validation, register/spill/occupancy reports and host compile-time comparison.

**Adopt only if:** Reduced target resource/stall proxy without corpus regression; final performance remains unqualified until authorized native work.

**Withdraw/rollback:** Profile-gate the cost change and retain upstream scheduling.

**Prerequisites:** A05, V03.

#### C04 Per-shader wave and CU/WGP decisions

**Layer:** compiler resource policy. **Status:** `proposed`. **Evidence:** [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** Wave selection and WGP policy already exist; WGP is disabled for LDS-using shaders in the inspected helper. Earlier blanket wave overrides did not justify adoption.

**Change:** Investigate metadata-driven choices only for demonstrably misclassified shaders, honor required subgroup size and validate topology assumptions before altering CU/WGP mode.

**Effect and uncertainty:** Potential shape-dependent improvement for reductions or memory-bound shaders; no universal Wave32 or Wave64 winner.

**Risks:** LDS throughput, subgroup semantics, register pressure and hardware hangs in known restricted modes.

**Offline validation:** Both-wave corpus with subgroup requirements, LDS usage, ISA and resource reports; preserve prior negative experiment decisions.

**Adopt only if:** Independent workloads benefit without established cross-workload regression; otherwise close the candidate.

**Withdraw/rollback:** Use current heuristics and all existing hardware exclusions.

**Prerequisites:** A05, C03.

#### C05 Legal vector-load and store formation

**Layer:** NIR and ACO memory lowering. **Status:** `proposed`. **Evidence:** [acnir](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/nir/ac_nir.c), [optimizer](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c).

**Finding:** Generic vectorization and load lowering already exist. Alignment, range, robustness, volatility and use patterns can leave scalar operations in AI shaders.

**Change:** Capture proven missed adjacent access patterns and improve vector formation while respecting Vulkan bounds and memory qualifiers.

**Effect and uncertainty:** Can reduce address/instruction overhead and improve coalescing; does not multiply physical memory bandwidth.

**Risks:** Out-of-bounds vector access, alignment and changed memory ordering.

**Offline validation:** Aligned/misaligned, tail, robust-access and volatile corpus with exact lowered access-range checks.

**Adopt only if:** Fewer legal operations without widening observable access or raising spill/resource cost.

**Withdraw/rollback:** Disable only the new combine rule; retain scalar fallback.

**Prerequisites:** V03, A01.

#### C06 Quantized unpack and scale instruction combining

**Layer:** NIR and ACO arithmetic. **Status:** `proposed`. **Evidence:** [optimizer](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp), [instruction](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/instruction_selection/aco_select_nir_alu.cpp), [acnir](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/nir/ac_nir.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** Q4/Q8 storage does not imply working integer-dot acceleration. Existing integer unpack, conversion and floating MAC lowering remains the supported basis.

**Change:** Optimize common bitfield, sign extension, scale and conversion patterns without assuming dot hardware or changing quantization formats.

**Effect and uncertainty:** Can reduce instructions for quantized clients; decode may remain memory-bound and exact gains are unknown.

**Risks:** Signedness, scale rounding, packed tails and overfitting to one GGML format.

**Offline validation:** Multiple quantization block shapes, exhaustive small integer domains, float-control cases and ISA comparison.

**Adopt only if:** Identical dequantization semantics and lower instruction/resource cost across more than one kernel fixture.

**Withdraw/rollback:** Retain established arithmetic lowering and no accelerated-dot capability.

**Prerequisites:** C05, V03.

#### C07 Uniform address and scalar-memory selection

**Layer:** compiler divergence and memory. **Status:** `proposed`. **Evidence:** [optimizer](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp), [scheduler](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_scheduler.cpp), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c).

**Finding:** ACO already uses divergence information and separate scalar/vector memory paths; no missing generic uniform-load implementation is asserted.

**Change:** Find incorrectly divergent or repeated uniform address calculations in the corpus; improve only safe scalar selection/commoning within memory-order constraints.

**Effect and uncertainty:** May reduce VGPR/address work for genuinely uniform read-only data; scalar cache pressure can negate benefits.

**Risks:** Incorrect uniformity, mutable buffers, helper-lane behavior and cache ordering.

**Offline validation:** Uniform/divergent address tests, mutable versus read-only memory, barriers and register-class snapshots.

**Adopt only if:** Uniformity proof and semantic equality precede any performance claim.

**Withdraw/rollback:** Use current divergence/selection logic for unproven cases.

**Prerequisites:** V03, C05.

#### C08 Subgroup lowering and LDS-aware lane operations

**Layer:** compiler subgroup lowering. **Status:** `proposed`. **Evidence:** [instruction](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/instruction_selection/aco_select_nir_alu.cpp), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [acnir](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/nir/ac_nir.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** Shuffle, permute and reduction lowering already exists. ISA-wide LDS properties do not by themselves establish PS5 bank behavior or a missed compiler transformation.

**Change:** Inspect reductions/broadcasts for avoidable LDS roundtrips or inefficient lane operations, preserving masks, subgroup size and cross-workgroup boundaries.

**Effect and uncertainty:** Potentially lowers LDS traffic or synchronization inside supported subgroup patterns. Kernel tile/layout changes remain client work.

**Risks:** Inactive lanes, non-power-of-two groups and incorrect reduction precision/order.

**Offline validation:** Wave32/64 lane/mask oracle, subgroup shape corpus and emitted barrier/LDS instruction comparison.

**Adopt only if:** Equivalent required subgroup semantics and fewer relevant operations; no automatic floating reduction reassociation.

**Withdraw/rollback:** Retain existing lowering for unsupported or numerically constrained patterns.

**Prerequisites:** A05, V03.

#### C09 Scratch and register-pressure reduction

**Layer:** compiler allocation and ABI. **Status:** `proposed`. **Evidence:** [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [scheduler](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_scheduler.cpp), [optimizer](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/aco_optimizer.cpp), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** The working PS5 profile uses buffer scratch and excludes the problematic flat-scratch path. Large live ranges can cause spill traffic even when source ALU counts improve.

**Change:** Make spills, scratch bytes and VGPR lifetimes explicit acceptance metrics; tune local recomputation/liveness only for demonstrated cases. Keep the proven scratch ABI.

**Effect and uncertainty:** Can remove expensive scratch traffic where spills exist; zero-spill kernels will not benefit from this route.

**Risks:** Compiler complexity and scratch-address correctness; unsafe retargeting.

**Offline validation:** High-pressure and zero-spill control corpus, ACO register validation and scratch access snapshots.

**Adopt only if:** Fewer spills without excessive ALU/compile-time cost or ABI changes.

**Withdraw/rollback:** Keep upstream register allocation/scheduling and buffer-scratch fallback.

**Prerequisites:** V03, C03.

#### C10 Profile-derived shader and pipeline cache identity

**Layer:** cache correctness. **Status:** `proposed`. **Evidence:** [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c), [cache](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_pipeline_cache.c), [build](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_profile.py), [members](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/driver/mesa/build_members.py).

**Finding:** Current profiles replace shader/winsys objects while retaining the physical-device cache UUID implementation and the same Mesa build-id override. Previous qualification recorded shared UUIDs across profiles; caches remain disabled.

**Change:** Derive identity from compiler-relevant source/profile/ABI input, rebuild the relevant identity object and cover disk, pipeline and shader-binary identities consistently. Include future adapter capability differences where compiler-visible.

**Effect and uncertainty:** Makes safe cache qualification possible and prevents incompatible profile reuse. This change alone does not improve warm live-pipeline execution.

**Risks:** Incomplete identity inputs and stale disk/application cache compatibility.

**Offline validation:** Deterministic identity tests, cross-profile invalidation, changed-patch/header cases and cache-header semantic checks.

**Adopt only if:** Different compiler-relevant inputs produce distinct verified identities; unchanged inputs reuse consistently.

**Withdraw/rollback:** Persistent caches stay disabled until a separate release gate passes.

**Prerequisites:** A01, A03, A05.

#### C11 Qualified persistent cache and compile concurrency

**Layer:** pipeline compilation. **Status:** `proposed`. **Evidence:** [cache](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_pipeline_cache.c), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c), [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md).

**Finding:** Mesa already has shader/pipeline caching and compilation machinery; production persistence is disabled because profile identity is not qualified. The generic platform also has default cache-directory setup that client policy must override correctly.

**Change:** After C10, compare memory cache, serialized pipeline cache and disk database separately; bound writer concurrency and corruption recovery. Measure process-cold, live-pipeline warm and weight-load phases separately.

**Effect and uncertainty:** Could reduce startup/recompile time for recurring pipelines; cannot be credited with improving kernels already resident in memory.

**Risks:** Stale/corrupt cache, storage exhaustion, thread behavior and silent cache policy mismatch.

**Offline validation:** Host serialization/identity tests and filesystem failure stubs; later separately authorized native cache compatibility tests.

**Adopt only if:** Cache isolation, correctness and bounded storage pass before activation; demonstrate reduced compilation time in matched cold conditions.

**Withdraw/rollback:** Keep both persistent cache types disabled and preserve the no-cache control.

**Prerequisites:** C10, A04.

#### C12 Instruction-by-instruction PS5 capability research

**Layer:** ISA and feature qualification. **Status:** `research_only_unverified`. **Evidence:** [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [caps](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/common/ac_gpu_info.c), [instruction](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/compiler/instruction_selection/aco_select_nir_alu.cpp), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** NAVI21 compatibility is not proof of every RDNA2 opcode. The port disables accelerated dots and upstream recorded failed v_dot4_u32_u8 computation; BF16/FP8 matrix, MFMA/WMMA paths are not exposed.

**Change:** Maintain an opcode/operand/precision matrix and host encoding/disassembly tests. Record unknown individual variants rather than enabling a family flag. Any future console test requires new authorization and a bounded safe fixture.

**Effect and uncertainty:** Could clarify conservative exclusions; no unsupported unit or theoretical INT8 gain is assumed.

**Risks:** Wrong results, unsupported instructions, unsafe hazards and global feature fan-out.

**Offline validation:** Public ISA comparison and host assembly/disassembly only. No opcode trial on the console in this review.

**Adopt only if:** Independent positive correctness and performance evidence plus complete lowering/capability coverage; negative cases remain excluded.

**Withdraw/rollback:** Retain all current feature exclusions and compatibility target.

**Prerequisites:** A05.

### Observability and qualification

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [V01](#v01-optional-structured-driver-telemetry) | Optional structured driver telemetry | P1 | high / medium |
| [V02](#v02-non-intrusive-timestamp-and-calibration-semantics) | Non-intrusive timestamp and calibration semantics | P1 | medium / high |
| [V03](#v03-workload-independent-compiler-and-driver-corpus) | Workload-independent compiler and driver corpus | P1 | high / medium |

#### V01 Optional structured driver telemetry

**Layer:** observability. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [bo](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_bo.c), [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c).

**Finding:** Submission telemetry prints a 10-second stderr window; several dump/annotation hooks are empty. Unsupported counters/read-register and GPUVM fault queries return no data.

**Change:** Add opt-in counters for allocations, cache lines, waits, lock hold, ring pressure, submit parts and compiler resources with explicit unsupported fields. Keep tracing off during timing and avoid private tensors/addresses in public output.

**Effect and uncertainty:** Locates real bottlenecks and prevents optimizing an inactive path; telemetry itself is not an inference speedup.

**Risks:** Observer overhead, contention and misleading busy/bandwidth estimates.

**Offline validation:** Disabled-path code/cost inspection and deterministic counter fixtures; validate schema and redaction.

**Adopt only if:** No work or formatting on disabled hot paths beyond the agreed gate; unavailable metrics remain unknown.

**Withdraw/rollback:** Disable diagnostics independently and preserve ordinary error reporting.

**Prerequisites:** A03.

#### V02 Non-intrusive timestamp and calibration semantics

**Layer:** measurement and query correctness. **Status:** `proposed`. **Evidence:** [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c), [physical](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c).

**Finding:** read_gpu_clock submits a helper packet, holds submit_lock while polling up to one second, and uses shared marker-page storage. It returns zero on failure. This calibration path can perturb work; normal GPU timestamp queries are a different measurement.

**Change:** Document clock domain and perturbation, validate query error/deviation handling and helper-storage lifetime after timeout. Prefer in-stream queries for operation timing; do not reuse ambiguous helper storage without a completion argument.

**Effect and uncertainty:** More trustworthy measurements and less calibration interference; no throughput gain promised.

**Risks:** Timestamp wrap, stalled helper ownership, false success and confusing 10 ns counter period with real timing accuracy.

**Offline validation:** Host helper state/failure fixtures, conversion/valid-bit tests and source audit of query callers; no GPU-clock sampling now.

**Adopt only if:** Failure is distinguishable as required by the caller contract; query storage and uncertainty remain correct.

**Withdraw/rollback:** Retain conservative query behavior or report unsupported under a reviewed feature change; never fabricate timestamps.

**Prerequisites:** Q08, Q12, V01.

#### V03 Workload-independent compiler and driver corpus

**Layer:** qualification architecture. **Status:** `proposed`. **Evidence:** [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json), [shader](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_shader.c).

**Finding:** Historical standalone tests cover bounded mechanisms; several tails and LLM CPU-reference gates remain unresolved. A MOSS timing alone does not represent future inference workloads.

**Change:** Version a corpus covering small/large GEMM, quantized unpack, reductions, memory-bound decode-like access, compute/copy, synchronization and multiple resource shapes; track ISA and all semantic requirements before performance selection.

**Effect and uncertainty:** Allows shared-driver decisions independent of one image model and catches regressions before costly integration.

**Risks:** Overfitting fixture shapes or confusing exact GPU A/B equality with correct CPU-reference quality.

**Offline validation:** Host compile/IR tests and existing evidence-schema review first; define later paired native cohorts without executing them.

**Adopt only if:** Each optimization has a model-independent benefit hypothesis, correctness oracle, tail policy and separate client-quality status.

**Withdraw/rollback:** Keep immutable controls and failed/inconclusive gates visible; do not remove unfavorable samples.

**Prerequisites:** A03.

### Alternative designs and client boundary

| ID | Candidate | Priority | Feasibility / difficulty |
| --- | --- | --- | --- |
| [X01](#x01-direct-native-agc-compute-comparison) | Direct native AGC compute comparison | P3 | unverified / high |
| [X02](#x02-rocm-and-hip-runtime-portability) | ROCm and HIP runtime portability | P3 | low / high |
| [X03](#x03-cuda-compatibility-or-source-translation) | CUDA compatibility or source translation | P3 | low / high |
| [X04](#x04-ssd-io-and-non-compute-special-hardware) | SSD I/O and non-compute special hardware | P3 | unverified / high |
| [X05](#x05-ai-kernel-and-application-opportunities-kept-separate) | AI kernel and application opportunities kept separate | P2 | high / high |
| [X06](#x06-multiple-ps5-inference-boundary) | Multiple-PS5 inference boundary | P3 | unverified / high |

#### X01 Direct native AGC compute comparison

**Layer:** alternative backend. **Status:** `research_only_unverified`. **Evidence:** [platform](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.c), [cs](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_cs.c), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md).

**Finding:** The current Vulkan driver already reaches AGC for native submission. Bypassing Vulkan would additionally require a public shader ABI, descriptors, dispatch and synchronization implementation; it does not unlock arithmetic hardware.

**Change:** Only after a CPU-cost attribution shows driver overhead dominates, design an isolated backend using public interfaces and identical compiler-generated kernel, memory, precision and fence conditions.

**Effect and uncertainty:** Potentially reduces API/command-management overhead for a narrow use case; kernel throughput may be unchanged.

**Risks:** Large duplicated runtime, missing public ABI and loss of reusable Vulkan semantics.

**Offline validation:** Public contract inventory and host command/ABI comparison; no proprietary SDK dependency and no native execution.

**Adopt only if:** A legal public interface and measured incremental benefit justify maintenance; otherwise keep shared Vulkan.

**Withdraw/rollback:** Keep the Vulkan backend and exact public API behavior; never replace it merely on theoretical appeal.

**Prerequisites:** A04, Q08, V01.

#### X02 ROCm and HIP runtime portability

**Layer:** alternative runtime. **Status:** `deferred_alternative`. **Evidence:** [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md), [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h).

**Finding:** PS5 has no established amdgpu/KFD/HSA execution substrate in this native environment. HIP source similarity does not provide queues, GPUVM, loader ABI or compatible device libraries.

**Change:** Inventory portable kernel algorithms separately from a runtime port; prefer expressing useful algorithms through supported Vulkan shaders. Treat a native HIP runtime as a separate feasibility project.

**Effect and uncertainty:** Algorithm reuse may help client kernels; a runtime rewrite has no demonstrated shared-driver speed benefit.

**Risks:** Very high maintenance, unsupported platform assumptions and unsuitable code licensing/dependencies.

**Offline validation:** Source/API dependency inventory against public implementations only; no installation or deployment.

**Adopt only if:** A complete public runtime dependency plan and clear advantage over existing Vulkan are required before investment.

**Withdraw/rollback:** Keep Vulkan/RADV/ACO; do not present a HIP build as supported PS5 execution.

#### X03 CUDA compatibility or source translation

**Layer:** alternative software interface. **Status:** `deferred_alternative`. **Evidence:** [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md).

**Finding:** CUDA binaries and NVIDIA-specific matrix instructions are not native AMD execution. Translation can reuse algorithms but cannot supply missing PS5 instructions or runtime services.

**Change:** Consider small source-level ports only for identified useful kernels; do not build a general compatibility layer as a driver optimization without a distinct reuse case.

**Effect and uncertainty:** Possible reduction in porting effort for selected code; no inherent hardware throughput advantage.

**Risks:** Compatibility surface, numerical differences and long-term engineering cost.

**Offline validation:** Public source/license inventory and algorithm-level mapping to supported Vulkan operations.

**Adopt only if:** A specific reusable kernel and lower total implementation cost than a direct Vulkan port.

**Withdraw/rollback:** Use the Vulkan source implementation and avoid dependence on proprietary runtime code.

#### X04 SSD I/O and non-compute special hardware

**Layer:** platform research boundary. **Status:** `research_only_unverified`. **Evidence:** [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [platform_api](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_platform.h).

**Finding:** Sony publishes custom I/O, SSD and audio/ray hardware, but no public evidence here establishes using those blocks as general AI matrix engines or a direct tensor streaming route.

**Change:** Keep loading/decompression/storage analysis separate from shader execution. Investigate only a public, supported API with an actual loading bottleneck; do not infer AI acceleration from dedicated media/audio/RT units.

**Effect and uncertainty:** Potential startup/load overlap is distinct from steady-state generation or token decode.

**Risks:** Unavailable public interfaces and confusion between storage and DRAM bandwidth.

**Offline validation:** Public API availability and offline load-path/source inventory only.

**Adopt only if:** A supported interface and a measured load bottleneck, without replacing proven memory visibility.

**Withdraw/rollback:** Keep existing loading and no special-unit dependency.

#### X05 AI kernel and application opportunities kept separate

**Layer:** client GPU kernel and application. **Status:** `client_scope_not_driver_implementation`. **Evidence:** [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md), [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md).

**Finding:** Attention tiling, GEMM epilogues, LoRA/ControlNet reuse, Q4 FFN, KV layout, prefill/decode and CPU-to-GPU operator migration depend on algorithms and tensor shapes. They cannot all be implemented as transparent driver changes.

**Change:** Record and hand off kernel tiling/fusion, F32-accumulated half input, quantized reuse, model residency, encoder GPU migration and KV layout as client candidates. Driver work supplies better legal code generation, allocation and submission to every client.

**Effect and uncertainty:** These may exceed a driver-only gain when they reduce tensor traffic or dispatch count, but no application speedup is estimated here.

**Risks:** Changing numerical quality, model behavior and coupling the driver to one model.

**Offline validation:** Specify equivalent operators and shapes, CPU references and traffic/dispatch models in the client repository; this audit makes no client edits.

**Adopt only if:** Client-owned correctness and performance evidence; no model-name rules enter the driver.

**Withdraw/rollback:** Keep the current application and shared-driver boundary.

#### X06 Multiple-PS5 inference boundary

**Layer:** distributed application. **Status:** `client_scope_not_driver_implementation`. **Evidence:** [contract](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/driver_integration_contract.md), [ledger](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/experiments/hardware-integration-ledger.json), [hardware](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/872cc1264ad8ba5d6b888b092968fa5858a38c58/docs/ps5_gpu_hardware_optimization.md), [winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c).

**Finding:** The native winsys exposes no cross-console GPU memory or external-fd sharing. Additional consoles do not create a larger coherent local GPU heap.

**Change:** Keep batching, replica routing or model partitioning at application/network level; document staging and communication rather than redesign local Vulkan as a distributed memory fabric.

**Effect and uncertainty:** Possible aggregate throughput from replicas; single-request latency can worsen with communication.

**Risks:** Network bottlenecks and distributed failure/quality behavior.

**Offline validation:** Offline communication/partition cost model only; no remote console access.

**Adopt only if:** A client-specific measured scale-out benefit and explicit network/ownership contract.

**Withdraw/rollback:** Use independent single-console execution and keep the local driver unchanged.

## 7. Effect estimates and interpretation

No new GPU timing, FLOPS, effective DRAM bandwidth or model generation time was
measured. Every new candidate has `achieved_speedup_claim: null`. A source
opportunity is not a performance result.

For an attributed serial fraction `p` improved by a factor `s`, the conditional
whole-operation speedup is `1 / ((1 - p) + p / s)`, before added overhead and
resource interactions. For example, if future measurements showed 5% of total
time in a path and halved that path, the estimate would be 1.0256x, or about
2.5% less time. Those 5% and 2x values are illustrative assumptions, not PS5
measurements. Parallel overlap requires a critical-path model instead.

Q02's N-to-one sampling, M01's word operations and Q04's removed allocations
provide operation-count hypotheses, not end-to-end multipliers. C10/C11 mainly
affect compatibility and cold compilation. M02 can help churn while having no
effect on an already resident stable model. Fixed hardware does not make these
workload fractions constants.

The Sony FP32 peak divided by nominal bandwidth gives approximately
`10.3e12 / 448e9 = 23.0 FLOP/byte`, an illustrative peak roofline intersection.
It does not measure the effective bandwidth, mixed-FMA issue rate, occupancy
or usable frequency of the running application. GEMM arithmetic intensity must
count actual bytes, reuse, accumulation type and FLOPs; a copy convention must
say whether it counts read plus write. No current utilization percentage is
derived from this calculation.

The current repository baseline contains selected H1/H3/idle mechanisms and
prior bounded results in the [current-profile report](experiments/current-driver-revalidation.md).
Those improvements must not be added arithmetically to speculative new effects.
Earlier 117.600-second WAI/LoRA/ControlNet and later MOSS warm-generation results
are different application/configuration records; neither is a universal driver
baseline or evidence for these new candidates. Match the exact source/profile,
application, model, settings, warmup and cache state before comparing them.

## 8. Five priority implementation tracks and staged replacement

| Order | Track and candidates | Required first deliverable | Stage success / rollback |
| --- | --- | --- | --- |
| 1 | Correctness foundation: A02, Q01, Q07-Q09, M04-M05, C10 | Independent patches and CPU failure/time/identity tests with no console access | Explicit failure/ownership and valid deadlines/identity; retain the current driver and disabled persistence until native permission and relevant gates |
| 2 | Build/platform replacement: A01, A03-A05 | Declarative dependency build and versioned adapter contract | Complete rebuild closure and preserved client ABI/address requirements; keep exact pinned archive/client artifacts |
| 3 | Queue/command redesign: Q02, Q04-Q06, Q12 | One-snapshot wait scan, immutable plan and bounded storage models | Exact packet/sequence output and no premature reuse, then later independent driver benefit; revert each factor independently |
| 4 | Memory manager: M01-M02, M06, M08 and T02 | Range/ownership/budget reference models and visibility matrix | Accurate one-pool accounting and bounded allocator work; retain original allocator and conservative flushes |
| 5 | Compiler-led throughput: V01-V03, C01-C09, T01/T04 | Corpus, missed-pattern evidence, ISA/resource reports | Semantic correctness and cross-client benefit without established slowdown; keep generic scheduling/wave policy and accepted H1/H3 control |

P0 work is not sold as speed optimization; it enables safer optimization of the
same subsystem. Do not place all changes in one unreviewable rewrite. A queue
or allocator may be replaced internally, but its contract, reference model,
independent branch and fallback must be reviewable before composition.

### Gates while console execution is prohibited

1. Finish source/spec review and manual documentation checks: this artifact.
2. Future authorized source implementation can add host tests for explicit
   guards, clock semantics, allocator/ring models, adapter ABI and failures.
   Host compiler/IR fixtures must use public sources and no native execution.
3. Record each candidate as implemented/offline-checked/native-prohibited,
   never passed or production-ready merely because host tests succeed.
4. Stop at the hardware boundary. Do not connect to check availability, sample
   counters, relink a title, load models or run a short GPU smoke test.

### Later native qualification, only after the owner lifts the prohibition

Start with the smallest model-independent correctness fixture, then long enough
batched operation cohorts for stable timings: FP32, half-to-F32, explicitly
separate packed-half, Q4/Q8 unpack/MAC, reduction, aligned/tail copies, dispatch,
wait-many, multi-thread submission, memory churn and failures that can safely be
tested without malformed GPU work. Repeat a fixed paired cohort with cold and
live-warm conditions separated, report CPU wall time and in-stream GPU time,
and preserve failed/tail evidence. Use predefined practical non-regression
margins and simultaneous confidence treatment; do not treat an inconclusive
interval as a pass or repeat until favorable. Numeric references must pass
their declared gates independently of GPU A/B equality.

Only after standalone benefit/non-regression assessment should WAI/MOSS and
LLM integration compare exact existing conditions. An unchanged MOSS time is
not a veto for a useful shared-driver mechanism. Conversely, a MOSS-specific
kernel win is not a driver result. No mandatory 30-minute run is introduced by
this review; duration must match an identified lifetime/thermal/stability risk,
and an earlier incomplete lifetime gate stays incomplete. Keep normal OS close,
original-artifact restoration and retained resources on uncertain completion.

## 9. Historical candidate reconciliation

Every one of the 19 historical `experiment/ai-*` entries in the existing
[integration ledger](experiments/hardware-integration-ledger.json) maps to
current candidate IDs in the inventory JSON. This preserves planning-only
Attention, FFN, KV, encoder, prefill/decode, AGC, async, HIP, CUDA and scale-out
ideas without relabeling them as tested driver implementations. Client-owned
algorithms remain X05/X06; no candidate is deleted merely because MOSS does not
exercise it. Earlier implemented/qualified mechanisms keep their historical
status; new variants in this audit have no new native qualification.

## 10. Review coverage and remaining uncertainty

The source inventory hashes selected PS5 winsys, BO, sync, command stream and
platform implementation; RADV physical-device/memory/queue/compiler/cache and
copy policy; selected ACO scheduling/optimization/selection; Mesa condition and
timeline utilities; downstream build/composition patches and integration rules.
It is a function-level audit with selected cross-layer callers, not an
exhaustive review of all compiler or graphics code. Some referenced modules
were inspected only at relevant functions. The public AMD documents describe
general hardware, and historical source observations retain their original
attribution. Source links are pinned even where a web renderer cannot fetch a
file; locally inspected file hashes are recorded.

Open questions include exact client-native adapter behavior, actual hot-path
fractions, fragmentation distributions, sustained clock/bandwidth, safe public
async interfaces and any unqualified opcode. All remain explicit unknowns.
The prior small change ratio is evidence about work completed, not upstream
perfection or absence of further improvement. This inventory is the next work
backlog; it does not change default activation or erase earlier limits.
