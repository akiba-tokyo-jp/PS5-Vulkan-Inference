# A01: dependency-aware source and archive preparation

Branch: `experiment/a01-dependency-build`. Prerequisite/control: A02 at
`7cf36b6`. This branch extends the builder beyond the original fixed object
replacement list while retaining pinned input and exact archive-layout checks.

The builder accepts a captured, valid compiler dependency report. Header edits
require complete report coverage and rebuild every dependent translation unit.
Source-tree dependencies are copied from pinned Git blobs into an isolated
overlay, and matching include paths are redirected before original paths.
New headers are allowed; unsupported deletion, rename, path escape, stale or
incomplete dependency information fails closed. `--rebuild-all` requires every
archive occurrence to have an unambiguous compile entry. No build graph or CI
is started by the builder. Capture the report separately with the read-only
Ninja tool `ninja -t deps` in the matching build directory.

Duplicate archive names are mapped by reference object digest and occurrence,
not by basename alone. Occurrence-preserving archive reconstruction also avoids
Windows command-length limits for large replacement sets. External generated
or third-party source inputs are recorded separately from pinned Mesa blobs.

Manual PC verification on 2026-10-23:

- Twelve dependency, overlay, input rejection and duplicate-occurrence cases
  passed under normal Python and again under `python -O`.
- The actual build database mapped all 704 archive occurrences; the captured
  report contained 716 valid dependency records.
- An isolated comment-only PS5 winsys header fixture correctly selected and
  cross-compiled all four dependent units: BO, command stream, sync and winsys.
  The archive layout and all unrelated member digests were preserved.
- Full 704-unit recompilation is an available preparation mode, not a completed
  verification claim from this four-unit fixture.

Run `python driver/mesa/test_build_plan.py` manually. Native execution remains
prohibited. No console connection, deployment or CI occurred. Keep persistent
caches disabled. Roll back to A02's builder and exact reference archive if the
new dependency or occurrence contract cannot be satisfied.
