# A03 follow-up: enforce the identity checker's compiler environment policy

Control: `4558a79483703d4160d6b257e68ca74373849acb`.
Independent branch: `pc-next/a03-identity-checker-environment`.

The standalone identity matrix previously reported that compiler environment
overrides were rejected without calling the shared production verifier. It now
calls `build_provenance.verify_compiler_environment` at entry, before and after
each compile/link/CPU process, and before publishing its result. Its manifest
names that verifier and the enforced boundaries. Override diagnostics contain
the variable name and never its value. The original Japanese path fixture and
the integer CPU oracle are unchanged.

Three focused unit tests passed normally and under `python -O`. They cover
`CPATH` and `CCC_OVERRIDE_OPTIONS` rejection before any compiler invocation,
both overrides appearing after a process returns, and an unchanged clean
process result. Failed entry checks publish no result. The negative assertions
also check that override values do not appear in the exception.

The five-case Windows CPU matrix passed once with the matching LLVM-MinGW
23.1.3 compiler package: five compilations, five links and five CPU executions.
Relocation through spaces/Japanese characters preserved the canonical identity
and object bytes. Optimization, define and header changes produced distinct
identities, and every output matched the independent integer oracle.

Private result: `.local/a03-guarded-identity-002/result.private.json`.
Result SHA-256:
`0e1987349e0a739b08da5fd839d209c3a437d14507ef6349f8781f0b1870aa89`.
Checker SHA-256:
`52fa38cdc8329e96ea372293d19048f665d4d5cf8a243d533e32e32d0e60af81`.

The actual command used Python UTF-8 mode so the retained Japanese dependency
path is decoded correctly on this Windows host:

```text
python -X utf8 -B driver/mesa/check_pc_identity_matrix.py --clang <matching-host-clang> --out .local/a03-guarded-identity-002
python -B [-O] -m unittest discover -s driver/mesa -p test_pc_identity_environment.py
```

An earlier attempt with the MSYS host wrapper stopped on a CP932/UTF-8
dependency-file decode error; its incomplete private staging remains at
`.local/.a03-guarded-identity-001.partial-f0793f8fa9334e8f945e6ba8b4af7828`.
That attempt is not counted as a passing matrix.

This change enforces the existing environment guard in a CPU checker. It does
not add a complete source/toolchain snapshot to that checker or qualify another
operating system, SDK, GPU, native runtime or client. No PS5 connection, network,
application change, deployment or CI occurred. Persistent caches stay disabled.
