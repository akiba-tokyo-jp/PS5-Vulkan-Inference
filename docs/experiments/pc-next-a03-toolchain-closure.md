# A03: Local compiler implementation closure

Control: `pc-next/a03-pc-path-flag-matrix` (`157a140`), with the sibling
C/C++ driver admission helper from `3d9d36a`. This unit changes build
provenance only. It does not activate a driver or a persistent cache.

The configured Windows Clang executable is a small target wrapper. Compiler
identity now includes its public wrapper source reference, versioned Clang
implementation, recursively imported package-local PE DLLs, package compiler
configuration files, and every versioned resource-header inventory. Invocation
basenames remain in canonical commands; selecting sibling C/C++ aliases does
not produce a different implementation identity. Missing non-system imports
and ambiguous wrapper dispatch fail closed. This is static PE inspection; it
does not load DLLs or execute the target wrapper.

Global preparation/publication boundaries use full content hashes. The optional
`verify(compile_step=True)` mode checks size, nanosecond modification time,
file identity, and inventory for toolchain-only inputs, while still hashing
other control inputs. Actual translation-unit dependencies remain separately
content-hashed. A same-size modification with a restored timestamp can evade
that limited per-unit metadata check, but is rejected by the mandatory full
boundary check. No per-unit full-DLL hashing is claimed.

System DLL imports are listed explicitly as unhashed operating-system inputs.
Arbitrary runtime-loaded plugins are not qualified. Nonempty compiler/config
environment overrides are rejected without recording their values. This
closure is not a claim to capture arbitrary operating-system behavior.

Manual PC results: 8 closure tests, 7 mixed-driver tests, and 44 build utility
tests pass in both normal and optimized Python. Fixtures cover real PE import
layouts, backend/config/resource identity changes, sibling identity, missing
imports, malformed images, inventory additions, metadata drift, and the full
hash check after a metadata-preserving modification.

Static capture of the installed LLVM-MinGW package recorded 340 control files,
including 320 resource headers and `libLLVM-23.dll`, `libclang-cpp.dll`,
`libc++.dll`, and `libunwind.dll`. Identity:
`ed242ea1aab0fa7d9fcc935e8f1782693f4bba81e84331977d91d41bed922455`.
Private capture: `.local/a03tc1/capture.private.json`. Both metadata and full
verification passed. No PS5, GPU execution, network, application relink, or CI
was used. Full driver cross-compilation is a separate integration gate.
