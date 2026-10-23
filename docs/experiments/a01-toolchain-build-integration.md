# A01/A03: complete-build toolchain verification integration

The complete-archive builder uses the A03 toolchain closure at full build,
archive and publication boundaries. The closure identifies the actual compiler
implementation, local PE-imported DLLs, package configuration and resource
headers, not just the small C/C++ dispatch wrappers.

Immediately around each compiler invocation, `compile_step=True` checks recorded
toolchain metadata and inventory, compiler environment and the remaining build
control contents. Actual source/header dependencies are content-checked for
that translation unit. Default verification remains full content hashing,
including at final publication. The per-invocation mode is not described as a
full DLL-content hash or a hermetic operating-system snapshot. System DLLs and
arbitrary runtime plugins remain outside the qualified package closure.

This integration keeps the full-archive preparation bounded while preserving
the declared drift gates. Exact full-build results belong in the A01 report.
No native execution, console access, application link or CI is performed;
persistent caches remain disabled.
