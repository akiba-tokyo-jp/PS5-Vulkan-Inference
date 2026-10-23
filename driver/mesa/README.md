# Shared PS5 Mesa/RADV driver profiles

This directory contains reusable PS5 compiler and completion improvements,
manual builders and offline checks. It derives from the pinned upstream PS5
Mesa/RADV/ACO port; see [upstream credits](../../UPSTREAM.md). Main includes the
selectable implementation. Independent branches preserve single-factor controls.
No builder deploys, runs the GPU or starts CI.

The primary merge criterion is standalone driver improvement with no established
slowdown in other tested work. MOSS whole-image speed is not a gate. Client-side
application/kernel tuning belongs to its own development work. See the
[integration contract](../../docs/driver_integration_contract.md),
[compiler results](../../docs/experiments/hardware-compiler-qualification.md) and
[cumulative results](../../docs/experiments/hardware-cumulative-idle.md).

## Offline architecture candidates

The new candidates and all 51 audit dispositions are recorded in the
[offline coverage report](../../docs/experiments/driver-development-offline-coverage-20261023.md).
`build_development_profile.py` prepares explicit full runtime/compiler candidates
from the pristine generic archive, checks the complete dependency closure and
ABI 3 generic adapter, generates the profile cache identity, and verifies the
exact second-stage semantic inputs. See the
[integration recipes](../../docs/experiments/offline-development-integration.md).
These candidates have no native qualification or default activation. Preserve
disabled persistence and require matching source/object/ABI and relink provenance
for every future application-native adapter. The legacy compiler-only builder
below preserves client-native objects; that behavior is not sufficient for the
new runtime/allocator ABI.

## Select a mechanism, not a model

| Profile | Driver/compiler content |
| --- | --- |
| `control` | Completion-snapshot correctness prerequisite |
| `mixed-fma` | Control plus H1 half-select conversion reduction |
| `vector-fma` | Optional vector half-select candidate; native qualification pending |
| `late-licm` | Control plus H3 conservative late LICM |
| `bounded-late-licm` | Optional bounded LICM alternative to H3; native qualification pending |
| `combined` | Control plus H1 followed by H3 |
| `cumulative-idle` | Combined plus cached already-observed idle completion |
| `cumulative-vector-licm-idle` | Vector half candidate plus historical H3 and idle |
| `cumulative-vector-bounded-idle` | Vector half candidate plus bounded LICM replacing H3, and idle |

`build_profile.py` applies the selected patches to pristine pinned sources and
rebuilds only affected members using the supplied native compile database. It
validates the original reference archive, expected client archive digest,
replaceable members and every unchanged member occurrence. Client-native
platform/allocator objects remain intact. Profiles contain no model names,
samplers, seeds or client graph policy. The existing shader numerical controls,
F32 accumulation, barriers and native address contracts remain applicable.

Supply local paths as explicit PowerShell variables, then run from the repository:

```powershell
python driver/mesa/build_profile.py `
  --mesa-source $mesaSource `
  --compile-commands $nativeCompileDatabase `
  --archive $clientPristineArchive `
  --original-reference $pinnedGenericReference `
  --expected-base-sha256 $clientArchiveSha256 `
  --llvm-ar $llvmAr `
  --profile combined `
  --out .local/profile-build-new
```

Mesa is pinned to `1ba9874f478657ccf6da72ce55f0260164cc0bd0` (26.2.0).
The pristine generic archive digest is
`149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.
Output is `libvulkan_radeon.experimental.a` plus a private provenance manifest.
Its historical filename does not activate a running title. Explicitly relink
the client and retain the original SELF and configuration for rollback.
Use a fresh output directory; never overwrite a qualified artifact.

`--capture-isa` adds the query-only executable-ISA diagnostic. It is optional
for controlled native tests, not a prerequisite for client integration. The
minimal comparison must use identical diagnostic/cache settings on both arms.

## Supporting tools and evidence

| Tool | Role |
| --- | --- |
| `build_members.py` | Manual selected-member patch build and archive comparison |
| `build_idle_marker.py` | Reproduce the earlier single-winsys control/candidate |
| `compose_cumulative.py` | Compose a verified cached-completion donor into an exact H1/H3 client archive |
| `replace_native_winsys.py` | Preserve earlier client-native members while replacing the qualified winsys |
| `check_completion_snapshot.py` | Actual-function host model reproducing 5/24 original false completions and zero in the fixed source |
| `check_idle_marker.py` | Actual-function idle, pending, concurrent-submit and marker-wrap checks |
| `check_fp16_select.py` | Actual host NIR/float-control checks for H1 |
| `check_late_licm.py` | Actual host NIR movement, exclusions and idempotence checks for H3 |

Host checks do not establish console execution. Start native qualification with
the model-independent [hardware fixture](../../benchmarks/hardware_optimization/README.md).
Record full outputs, real ISA/resources, CPU/GPU intervals and independent launch
pairs. Use the LLM fixture for a client regression; exact A/B equality does not
erase its existing failed CPU-reference NRMSE gate. Report uncertain tails and
qualified scope honestly. A hot-query gain is not universal inference speed.

## Cache, lifetime and deployment contract

Persistent shader and pipeline caches must remain disabled before client
backend initialization for the current profile builds. A cache-enabled release
needs native qualification of a distinct compiler/driver cache identity; the
historical compiler-only procedure does not provide it. The new offline recipe
verifies identity inputs on PC without qualifying native cache reuse. Match model/precision/cache conditions in a
comparison, but do not add model-specific behavior to the driver.

Preserve client platform/allocator members and native GPU-visible allocation,
shader/table windows, dependency/visibility barriers and successful completion
before reuse. Queue count is not proof of independent GPU engines. Uncertain
completion retains resources until normal OS title close. Do not force-kill,
reset the GPU, alter firmware/registration or manually release in-flight storage.
Restore and validate the saved original client after console tests. Keep raw
logs, prompts, credentials, model weights and runtime binaries private.
GitHub Actions, other CI and `make ci` remain prohibited.
