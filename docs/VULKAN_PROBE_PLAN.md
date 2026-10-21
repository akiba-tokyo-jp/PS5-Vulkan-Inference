# Driver validation principles

PS5 Vulkan Inference derives from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The original
[upstream probe plan](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_PROBE_PLAN.md)
established the hardware-probe approach. This page states the principles this
downstream carries forward; current results belong in
[the active status](VULKAN_PROBE_ACTIVE.md).

## Architecture and responsibilities

Vulkan applications reach a statically linked RADV runtime. SPIR-V is lowered
through Mesa NIR/ACO; the PS5 winsys manages native allocation, submission,
completion, cache handling, and display integration. PS5 native services replace
Linux DRM/KFD interfaces. Public SDK declarations do not by themselves prove a
particular GPU operation or Vulkan feature works.

Driver code owns capabilities, addresses, queues, synchronization, and cache
contracts. Compilers own generated instructions. Kernels own arithmetic/reuse;
applications own models, graphs, workspace, and quality policy. Change only
one layer/factor in an isolated comparison unless the experiment explicitly
defines and justifies a combined change.

## Evidence gates

1. Pin inputs and identify exact source, toolchain, SDK, shader, archive, and SELF.
2. Check compilation, ABI, imports, member differences, and host references manually.
3. Start native verification with a bounded minimal program and exact readbacks.
4. Check timeouts, concurrent API use, wrap/interleaving models, and resource lifetime.
5. Compare real applications with identical models, fixtures, precision, and caches.
6. Apply predeclared quality, capacity, stability, and latency gates before adoption.

A gate proves only its own scope. Advertised Vulkan versions are not conformance
certification. Upstream CTS reports do not qualify this fork's modified archive.
API queue count does not establish separate hardware queues or true overlap.

## Invariants retained from upstream research

- GPU-dereferenced tables must live in suitable GPU-visible allocations.
- Preserve shader-code/table address-window requirements; ordinary device-memory
  descriptors can have different address-width rules.
- CPU image access must use the measured format/sample/tile layout, not assume rows.
- Preserve native command-pointer conventions, initial state, and required barriers.
- Completion requires the correct ordered marker/fence, independent of presentation.
- Never replace a required cache operation or dependency with timing assumptions.
- Do not recycle buffers, command storage, descriptors, or mappings before completion.
- Preserve the loader's ELF/RELRO alignment and native ABI requirements.
- Do not requeue known faulting indirect-buffer probes or invent unsupported ISA.

Detailed findings and their historical provenance are indexed in
[HARDWARE_FINDINGS.md](HARDWARE_FINDINGS.md). A PS5 compatibility target such as
NAVI21 is a compiler/profile choice; preserve the actual console workarounds.
BC-250, Linux amdgpu, ROCm, and PC display drivers are reference platforms rather
than drop-in PS5 components.

## Operational rules

Use one identified native GPU title, bounded work, durable logs, successful
fences before free, and the ordinary title shutdown path. Preserve the original
application and restore it after experiments. Uncertain completion retains
resources until normal OS closure. Do not deliberately fault/reset the GPU.
All CI, including GitHub Actions and `make ci`, is prohibited.

The [AI specification](ps5_ai_gpu_optimization_spec.md) defines benchmarks and
future proposals. The [experiment guide](experiments/README.md) separates plans,
implementations, measured outcomes, and acceptance.
