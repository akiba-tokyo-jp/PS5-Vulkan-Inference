# A03: retain compiler working-directory semantics across Windows junctions

Verification branch: `pc-next/a03-logical-build-directory`.
Control: `c40402bcd9e63d6d7fab509a42161816a41cfa7a`.
Implementation: `28e9fb96d8b85504d40cfd0e445ec33612c428b7`.
The [result ledger](pc-a03-logical-build-directory.json) records immutable input
hashes, actual dependency coverage, and dedicated fixture log hashes.

## Observed preparation failure

The complete-build coordinator passed a canonicalized compile-database filename
to its children. The captured build directory was a Windows junction, while the
source directory was a separate regular directory in the logical workspace.
Canonicalizing the database moved its apparent parent to the archive drive.
Resolving the unchanged Ninja report's `../../../vendor/...` relative paths
against that parent selected a nonexistent physical sibling source directory.

The compile database's declared compiler working directory retained the correct
logical workspace path. Resolving a source-relative path against that directory
matched actual Windows file-open semantics. `build_plan.absolute` already did
the correct thing when given the original logical directory; using the database's
canonical parent as the report base caused the observed failure.

The fresh complete-build attempt failed during dependency-snapshot preparation
with zero compiled objects in all four shards. The last two profile attempts
were canceled before objects were produced. These events do not establish a
compiler, native runtime, GPU or driver regression. Earlier failed preparations
remain private and are not reused as completed build inputs.

## Implemented guard

`dependency_build_directory` requires a nonempty compile database with one
unambiguous absolute declared working directory. Its physical identity must
equal the compile-database parent's physical identity. Empty, relative, missing,
unrelated or multiple distinct logical declarations fail closed. There is no
fallback that searches for missing files or substitutes a source tree.

The Ninja dependency report is parsed against that validated logical directory.
The coordinator preserves the lexical absolute database filename when launching
shards. Windows parent components are explicitly normalized before final
filesystem resolution in `absolute`; POSIX resolution semantics remain intact.
Source entries, report outputs and generated headers still receive canonical
identities for the existing content/provenance checks.

## PC verification

Nine owned real-junction fixtures passed normally and under `python -O`, with
zero skips. They cover logical source paths, generated build headers, a
canonical database filename, mixed absolute/relative dependency entries, fresh
Make dependencies, alias ambiguity, and invalid declarations. A tiny actual PC
Clang compilation reads the logical source and generated header while a header
at the wrong physical sibling location contains a deliberate `#error`. The PC
object is checked as x86-64 COFF and is never executed.

Junction creation requires a host execution context that permits that operation.
The dedicated qualification runs used reviewed execution outside the restricting
sandbox. The fixture explicitly reports a skip when junction creation is denied;
such a skip is not counted as a completed junction test. The normal and optimized
focused suites each passed all 59 checks with the junction fixtures executed.

A read-only preflight used the unchanged original database, report and generic
archive, deliberately passing the database's canonical filename. All 704 archive
occurrences mapped to source entries, all 704 outputs had dependency records,
and all 2,292 distinct dependencies existed: 105 under the actual generated build
directory and 1,127 under the pinned source tree. Missing dependencies: zero.
The original report SHA-256 remained
`46b2d5f2f42cd35637880dc3c73817ab2ba06c4095cd576999f43928cdc083aa`.

This preflight does not compile all 704 units or qualify their completed archive.
Fresh full-build and profile publication still require their own evidence. No
original database, report, vendor source, build junction or SDK was modified.
PS5 operations, native execution, application relinking, deployment, network and
CI were zero. Persistent caches remain disabled.
