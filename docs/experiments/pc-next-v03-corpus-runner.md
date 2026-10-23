# V03: Independent corpus combinations and linked runner failure paths

Control: `pc-next/x06-partition-transport-model` (`43ea31a`). The existing
standalone corpus runner is now actually linked and executed on the PC against
owned CPU implementations of its public Vulkan service declarations. No
Vulkan loader or PS5 adapter is linked. The stub dispatch deliberately copies
one input word on the CPU; it does not interpret SPIR-V or emulate a GPU.
The tiny shader header is a lifecycle fixture, not a valid executable kernel.

Twenty process cases pass in normal and optimized Python: invalid arguments,
zero iterations, missing input, unaligned shader bytes, unavailable loader,
no device, invalid timestamp period, device/buffer/allocation/bind/map/shader/
pipeline failures, ambiguous submit/wait, completed query failure, zero
timestamps, wrong output, and CPU-copy reference success. Trace assertions
check that ambiguous completion releases no resources and proven-idle paths
close the instance. The successful CPU-copy path frees all three buffer/memory
pairs. The real runner now enumerates a bounded device inventory instead of
failing on multiple physical devices, and rejects nonfinite/nonpositive clock
periods. Run `check_pc_corpus_runner.py` with explicit host Clang, public
Vulkan header directory, and a fresh output path. Evidence: `.local/v03pc1`
and `.local/v03pc2`.

Seven CPU reference tests pass in normal and optimized Python, including
half-input GEMM followed by reduction, synthetic Q4 output followed by half
storage, and ten invalid/budget inputs rejected before data generation.
Preparation now publishes transactionally and bounds dimensions/work. All
13 existing independent cases were prepared again; five actual shaders were
compiled and validated for Vulkan 1.2. Evidence:
`.local/v03corpus1/manifest.private.json`. These are CPU references and valid
shader artifacts, not GPU execution or measured throughput.

The separate host loader admission attempt returned -9
(`VK_ERROR_INCOMPATIBLE_DRIVER`) from instance creation, with no devices;
root evidence is `.local/pc-vulkan-admission.private.json`. Consequently no
host GPU arithmetic or speed is claimed. Native timing, numerical output,
completion reliability, long-run behavior, and all PS5 tests remain pending
separate permission. Persistent shader/pipeline caches remain disabled in
the driver policy. No PS5 operation, network, application relink, or CI ran.
