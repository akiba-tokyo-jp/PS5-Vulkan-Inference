# PS5 Vulkan Inference

Private downstream of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan).
The upstream history and license notices are retained. `upstream` names that
repository; `origin` names this private downstream.

## Scope

The owner completed the PS5-side work and authorized development and console
verification. The current scope is common Vulkan/RADV driver acceleration for
MOSS and LLM inference. Begin with a standalone minimal Vulkan program, then
validate application regressions separately. Application-specific FFN changes
are outside this phase. See [the GPU optimization specification](docs/ps5_ai_gpu_optimization_spec.md).
A host check is not console evidence and does not establish a speedup, Vulkan
conformance, or inference correctness.

Console work now uses ordinary registered-title launch/close, independent owner
and idle verification, and bounded tests. Preserve the original application and
restore it afterwards. Never overlap GPU titles or manually free resources
after uncertain completion. Do not change firmware or system registration.

## Source provenance

- Upstream: `https://github.com/mihawk-99/PS5_Vulkan`
- Import commit: `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`
- RADV/Mesa source pin: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`
- The upstream probe plan and historical hardware results describe upstream
  work, not measurements made by this downstream.

GitHub Actions is disabled at the private repository level before its first
push. The inherited packaging job also has an upstream-repository guard. Do not
start GitHub Actions or any other CI, including manual workflow dispatches.
Manual local builds/tests are allowed; CI remains prohibited.

Independent improvement branches and the manual, offline result checks are
listed in [the experiment guide](docs/experiments/README.md). Their existence
does not mean the improvements are implemented or measured.
