# X01: Public compute backend admission

Control: `pc-next/q11-cpu-queue-contract` (`4004109`). A CPU validator now
requires explicit public shader, descriptor, dispatch, completion, visibility,
and fault ownership ABIs, source/license provenance, and an identical-kernel
comparison plan. Unknown fields and proprietary dependencies fail closed.
Even a complete synthetic proposal never enables execution: no standalone
native backend is implemented.

Five tests pass in normal and optimized Python, including all 9 required
fields with four missing/unknown forms each, nonpublic inputs, and a dependent
upload/compute CPU reference. Run `python -B
driver/mesa/test_pc_backend_admission.py`.

The source-backed boundary remains the public `radv_ps5_platform.h` and
`radv_ps5_cs.c` in pinned PS5_Mesa: native submission already exists beneath
Vulkan, but that does not provide a standalone shader runtime. Native AGC
comparison remains unsupported until those public ABIs and ownership semantics
are actually implemented and reviewed. Hardware tests require new permission.
No timing benefit, GPU execution, PS5 access, SDK dependency, or CI is claimed.
