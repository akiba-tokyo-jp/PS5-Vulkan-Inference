# A01: interrupted complete-archive attempt

Branch: `pc-next/a01-full-archive-rebuild`.
Source: `fb523df4b7e1addd745cee789b6be606d9743ce8`.

The `a1f3` attempt did not complete. The compiler failed while compiling
`spirv_to_nir.c` with the exact diagnostic: `fatal error: error in backend:
IO failure on output stream: No space left on device`. The filesystem had
zero free blocks at that time. This is a recorded PC storage failure, not a
successful archive or native execution result.

After failure, the original private staging retained 562 object files, source,
dependency files and compiler logs. This observed file count does not establish
the required complete 704-member proof. The failed compiler log SHA256 is
`c2f39fe54226f3c80b93805beac2a7a837874fb2b8a390307741e49d952acf2c`.
No failed-run objects are admitted as a replacement for a fresh complete run.

Recovery preserves original input/rollback artifacts and the failure evidence.
Closed generated aggregate copies are removed only after verifying their
manifest/base digest and all retained replacement objects, allowing exact
reconstruction. The new capacity-gated complete-build path compiles independent
object shards and composes one checked archive; its actual success belongs in
a separate report. No success is inferred here from the completed first two
selectable-profile builds.

The [JSON record](pc-a01-interrupted-full-build.json) retains the exact failure
and scope. No PS5 connection, native execution, application change, cache
enablement or CI occurred.
