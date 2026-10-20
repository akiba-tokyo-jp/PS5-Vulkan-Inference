# PS5 Vulkan Inference

Private downstream of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
The upstream history and license notices are retained. `upstream` names that
repository; `origin` names this private downstream.

## Scope

Develop PS5-specific inference improvements with reproducible host checks.
Keep experiments opt-in and separate from the established application and RADV
archives. A host test, cross-compilation, or simulation is not console evidence
and does not establish a speedup, Vulkan conformance, or inference correctness.

**Console work is deferred until the owner confirms MOSS Image has completed.**
Do not connect to the PS5, deploy, launch, stop an application, collect console
logs, change firmware, or run console benchmarks in this phase. Completion of a
host check does not remove this restriction.

## Source provenance

- Upstream: `https://github.com/mihawk-99/PS5_Vulkan`
- Import commit: `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`
- RADV/Mesa source pin: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`
- The upstream probe plan and historical hardware results describe upstream
  work, not measurements made by this downstream.

The inherited packaging workflow is restricted to the upstream repository.
Downstream CI runs host-only inference checks; it never deploys an application.
