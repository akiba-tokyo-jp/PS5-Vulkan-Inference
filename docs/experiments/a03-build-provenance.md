# A03: reproducible compile inputs and private provenance

Branch: `experiment/a03-build-provenance`. Control: A01 at `1c9893e`.

Build manifests now identify the downstream revision and tracked dirty state,
builder source digests, compiler and archiver digests, public SDK revision when
available, compile database, patched source contents, compiler flags and the
transitive dependency inventory. Dependencies are checked before and after the
build to reject concurrent changes. Generated/SDK inputs remain distinct from
pinned Mesa blobs. Full commands, paths and dependency records stay private.

Stable file/debug prefix mappings remove temporary output directory names from
compiled code. A canonical input identity excludes output/dependency filenames
while retaining semantic compiler flags and source/dependency digests. It is a
cache-identity foundation, not permission to enable persistent caches.

Manual PC verification on 2026-10-23:

- Six canonical identity/path/flag cases passed in normal and optimized Python.
- Two actual control-profile cross-compilations in different fresh directories
  produced byte-identical archives and equal canonical compile-input identities.
  The complete dependency inventory was present in both manifests.
- The pinned archive's layout and unrelated member digests remained intact.
- No title was relinked or activated; no PS5 connection, execution or CI occurred.

Run `python driver/mesa/test_build_provenance.py` manually. Keep manifests local
and publish only selected non-private results. The exact source and profile
must accompany later application relink provenance. Roll back independently
to A01's builder; persistent shader/pipeline caches remain disabled throughout.
