# A01: Objects-only complete-build shards

Control: `1a31fa577df21aa6aab4784c85f6d2638d6adda0`. Independent branch:
`pc-next/a01-object-shard-build`. The manual `build_members.py` entry point adds
`--objects-only --rebuild-all --object-shard-count N --object-shard-index i`.
Objects-only mode requires a complete mapped selection, 2 <= N <= 8,
0 <= i < N, and N no greater than the total member-occurrence count. Shard
arguments on an ordinary archive build fail closed. Missing attributes retain
the old ordinary-build defaults.

The full `select_closure(..., rebuild_all=True)` result is sorted before taking
keys `[i::N]`. Every selected occurrence keeps its exact compiler command,
patch/overlay preparation, fresh compiler dependency stabilization, per-unit
checks, full boundary hashes, and source/control provenance. The aggregate
archive step alone is skipped. Normal builds additionally require every
selected archive occurrence to equal its actual compiled object hash; merely
leaving a selected member unchanged or inserting the wrong object is rejected.

An object shard is published atomically as `ps5-selected-mesa-objects-v1`.
It retains `rebuilt_members`, commands, dependencies, patches and provenance.
`archive_sha256` and `changed_members` are null. Additional fields are:

| Field | Meaning |
|---|---|
| `object_shard` | `{count, index, total_member_occurrences}` from the complete sorted selection |
| `compiled_objects` | Ordered `{member: [name, occurrence], sha256, bytes}` rows from actual ELF output files |
| `dependency_snapshot_sha256` | Private raw original absolute path -> expected content hash map |
| `preparation_output_directory` | Private exact atomic staging directory prefix used during compilation |
| `provenance.control_inputs_sha256` | Existing complete control-input records, now also binding each compiled output |

Object names remain `<completed-shard>/<member>` for occurrence zero and
`<completed-shard>/occurrence-<n>/<member>` otherwise. Consumers derive paths
from the known completed directory and member keys, never from stored commands.
The coordinator must validate the exact known atomic staging prefix before
relocating only paths inside it, rehash all retained dependency/control/output
proofs after all children finish, establish complete disjoint coverage, and
compose one ordered archive. A shard cannot be consumed as a completed cache
identity or standalone development profile.

Seven focused tests pass normally and under optimized Python. They cover every
supported shard count over 704 occurrences including duplicates, exact complete
coverage/no overlap, invalid arguments, ordinary defaults, output naming, ELF
output byte records, post-record mutation, wrong/unchanged/swapped replacements,
and rejection by the existing cache/profile consumers. The full local utility
suite passes 199 tests in normal Python and 199 with `-O`. The checked
`build_members.py` SHA-256 is
`763085976c5dba483a7cc5f71a291048c94c90ec16e92cc582ebdb2d229fbca3`.
This branch does not itself claim a fresh
704-member compilation; actual shard execution/composition is the integration
coordinator's gate. No SDK/vendor/toolchain write, native/GPU execution, PS5,
application change, persistent-cache activation, network or CI is involved.
