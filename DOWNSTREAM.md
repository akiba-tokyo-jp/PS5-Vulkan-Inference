# PS5 Vulkan Inference

Private downstream of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
The upstream history and license notices are retained. `upstream` names that
repository; `origin` names this private downstream.

## Scope

The current task is research, comparison, and specification only. See
[the GPU optimization specification](docs/ps5_ai_gpu_optimization_spec.md).
Do not modify the driver, shaders, or application implementation in this phase.
A host check is not console evidence and does not establish a speedup, Vulkan
conformance, or inference correctness.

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

GitHub Actions is disabled at the private repository level before its first
push. The inherited packaging job also has an upstream-repository guard. Do not
start GitHub Actions or any other CI, including manual workflow dispatches.
Only local document and evidence consistency checks are part of this task.

Independent improvement branches and the manual, offline result checks are
listed in [the experiment guide](docs/experiments/README.md). Their existence
does not mean the improvements are implemented or measured.
