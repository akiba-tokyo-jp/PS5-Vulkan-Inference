# V03 native-entry follow-up: preserve finite checks with the pinned public SDK

Control: `162df635c21c3459279e62a3410047e5e11ffe6d`.
Independent branch: `pc-next/v03-corpus-sdk-finite`.

The actual control-profile corpus artifact build reached the strict native C11
compile and failed at the public SDK's `isfinite` macro. Its `_Generic`
associations include qualified floating types that Clang diagnoses after lvalue
conversion (`-Wunreachable-code-generic-assoc`); `-Werror` correctly stopped the
build before linking. Private failure evidence remains in
`.local/.v03-link-control-corpus-001.partial-5c4342b08bde45d08f911274f892c54a`.

The maintained native entry now includes `math.h`, then selects Clang's
type-generic `__builtin_isfinite` under the explicit `__PROSPERO__` and
`__clang__` guard. It preserves the standard finite classification and single
argument evaluation. The original corpus's timestamp-period rejection remains
active. No diagnostic is suppressed, and neither `corpus_runner.c` nor any
SDK/vendor/toolchain file changes.

`check_standalone_finite.py` exercises the actual staged entry twice. Removing
only its compatibility block reproduces the pinned SDK warning with the native
target and strict flags. The unchanged corrected entry cross-compiles to an
x86-64 PS5-target ELF object with the same flags. Neither object is executed.

The checker also extracts that exact production block into a Windows CPU
fixture. Independent expected results come from IEEE exponent fields across
every float/double exponent and sign, with zero/one/full and sampled mantissas.
Each run checks 603,648 values, 1,207,296 classifications including const/volatile
operands, and two single-evaluation cases. Both normal Python and `python -O`
runs pass. The checker verifies a Windows x86-64 PE header before executing only
that CPU fixture. The 15 standalone admission tests also pass normally and under
`-O`.

Successful private reports are
`.local/v03-corpus-finite-normal-004/result.private.json` and
`.local/v03-corpus-finite-optimized-004/result.private.json`. Earlier unsuccessful checker
trials retained the successful target compile but failed the host-only fixture
link because disabling the compiler's normal Windows configuration selected an
unavailable GNU linker/runtime. Those incomplete trials are retained and are
not counted as passing regressions. The completed checker uses the normal host
compiler configuration and explicit LLD; the native compile keeps its explicit
PS5 target and `--no-default-config`.

The reports record named wrapper/linker, source, SDK math and Vulkan header
inputs and commands. This focused regression does not claim a complete compiler
or header closure; the standalone artifact wrapper supplies its stronger input,
archive/profile/ABI and source-drift gates separately. Actual completed
per-profile corpus links still require fresh local artifact runs after capacity
recovery. The vector-H3 minimal attempt failed separately because the C: drive
filled during `ld.lld`, and its incomplete output is retained at
`.local/.v03-link-vector-h3-minimal-001.partial-93c0a98325264a1faf19bbcd12937edc`.
That capacity failure does not count as a successful link or an ABI failure.

No PS5 connection, native execution, deployment, network, application edit or
CI occurred. Persistent caches stay disabled. These are target compilation and
CPU finite-classification checks, not GPU numerical or performance evidence.
