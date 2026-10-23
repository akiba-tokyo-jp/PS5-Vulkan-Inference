# V03 mandatory path follow-up: Resolved shader inventory

Control: `pc-next/v03-safe-corpus-paths` (`266cc6c`). Safe shader components now
also resolve beneath the selected corpus's fixed shader directory before any
compiler/output work, and are resolved/checked again immediately before use.
The earlier component predicate already rejects backslash, drive, UNC and
reserved-device filenames; this adds the explicit resolved-source boundary.

Five corpus path tests pass in normal and optimized Python. The added test
models an otherwise safe `gemm.comp` resolving outside the shader inventory,
and asserts rejection before compiler invocation with no output/staging writes.
This uses a controlled path-resolution fixture without host symlink privileges.
Both this commit and `266cc6c` are required for path admission. No native/GPU/
PS5 execution, application change, network, cache activation, or CI is involved.
