# X02: Code-object structure and runtime admission

Control: `pc-next/x01-public-backend-admission` (`9b27e3f`). A bounded CPU
inspector handles the public ELF64 little-endian format and `EM_AMDGPU` (224),
program/section ranges, load alignment and permissions, and note payloads.
It rejects truncation, excessive tables, arithmetic/range errors, overlapping
load ranges, writable executable segments, and unsupported extended counts.
The parser never maps, loads, relocates, or executes GPU code.

Seven manual tests pass in normal and optimized Python. Inputs are explicitly
synthetic public-format fixtures, not compiled PS5 or HIP binaries. Unknown
OSABI, ABI version, and flags are reported as raw values; structure does not
qualify an ISA, device-library ABI, or runtime. All native load results remain
false. Run `python -B driver/mesa/test_pc_code_object.py`.

The separate runtime gate requires public agent discovery, queues, GPU virtual
memory, completion signals, fault ownership, a loader, device libraries,
target ISA qualification, and legal source provenance. Each missing requirement
is tested. Even a synthetic complete proposal has no implemented loader.
The existing PS5 platform winsys provides neither an established KFD/HSA
substrate nor a qualified HIP runtime. Reusing kernel algorithms through
Vulkan remains the practical path; native ROCm/HIP is still unsupported.

No speedup, GPU execution, application change, PS5 operation, network, SDK
dependency, or CI is claimed. Native admission needs actual public runtime and
ABI implementations plus separately authorized device qualification.
