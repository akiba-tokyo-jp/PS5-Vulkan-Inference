# A02: fail-closed manual build preparation

Branch: `experiment/a02-build-guards`. Control:
`964a5114995787cfd8981209137ebf19d9fb532e`.

Operational checks in the five archive build/composition tools now raise
explicit `BuildInputError` failures. They remain active under `python -O`.
Completed directories and replacement files are published by a final rename;
failed private staging remains marked incomplete and cannot appear at the
requested final path. No existing output is overwritten. The pinned archive,
member occurrence and source checks remain in place.

Manual PC verification on 2026-10-23:

- Six unit cases passed under normal Python and again under `python -O`:
  invalid input, output containment/existence, successful publication, failed
  publication, malformed archive and duplicate member occurrences.
- The actual pinned PS5 control-profile cross-compilation completed on the PC
  under `python -O`; exactly the intended winsys member changed and the other
  archive members were preserved. This was a build, not PS5 execution.
- The immutable vendor checkout remained unchanged. No console connection,
  deployment, GPU operation or CI occurred.

Reproduce manually with `python driver/mesa/test_build_checks.py` and
`python -O driver/mesa/test_build_checks.py`. Native qualification is prohibited
and has not been claimed. Persistent shader/pipeline caches remain disabled.

Rollback is the independent control branch. Failed private staging can be
examined before any separately authorized cleanup; it is not a valid driver
artifact. This change does not qualify a profile's performance or client ABI.
