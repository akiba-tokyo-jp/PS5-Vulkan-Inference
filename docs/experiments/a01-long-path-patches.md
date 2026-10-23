# A01 follow-up: captured patch paths on Windows

Control: `bbd41f5`. Branch: `pc-next/a01-long-path-patches`.

Earlier nested preparation reached Windows Git's path-length limit when opening
a captured patch. A short output name was a successful workaround. Patch check
and application now both use process-local `core.longpaths=true`; no repository
or global Git setting is changed. Manual archive builders, shader checks and
the granule allocator checker use the shared command constructor.

Three checks pass normally and under `python -O`. A real captured patch path
longer than 260 characters fails with explicitly disabled long-path handling,
then passes check and application through the helper. The check alone leaves
the source unchanged; application produces the expected complete file. Local
Git configuration remains byte-for-byte unchanged. The ordinary short-path
case also passes.

This fixes preparation portability, not GPU performance. Source/patch admission
checks, pinned overlays, transactional publication and persistent-cache policy
are unchanged. No PS5 connection, native execution, application link or CI was
performed. Rollback returns to the control tool and uses a short fresh output.
