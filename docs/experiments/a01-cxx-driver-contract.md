# A01 follow-up: complete-archive C/C++ compiler identity

Control: `197d11e`. Branch: `pc-next/a01-cxx-driver-contract`.

The first full-archive preparation correctly stopped before compilation because
the existing gate accepted only one executable path. The configured archive
contains both C and C++ sources; its Clang C and C++ driver executables contain
the exact same compiler binary. This was a build-tool limitation, not a native
GPU result.

The builder now accepts either one absolute compiler or the sibling `clang` and
`clang++` pair with identical binary digests. Each executable is captured and
guarded independently. Different binaries, directories, unrelated driver names,
missing files and relative paths fail closed. Canonical commands retain each
driver name, so C and C++ invocations do not acquire the same semantic identity.

Seven manual checks pass normally and under `python -O`. The complete 704-member
cross-build has its own follow-up report; these checks do not claim that build
completed. No PS5 connection, native execution, application relink or CI occurs.
Persistent caches remain disabled. Rollback selects the control builder and
retains its one-driver restriction.
