# A01 mandatory follow-up: Ordered archive member occurrences

Control: `06de189`. Independent branch:
`pc-next/a01-archive-member-order`. This changes manual build/publication guards
only; no compiler, driver, runtime, adapter, application, or cache policy changes.

Dictionary key-view equality compared sets and admitted changed insertion order.
The shared `archive_layout.require_same_member_layout` now compares the exact
ordered `(member name, zero-based occurrence)` sequence and rejects malformed
or reordered occurrence inventories. Nine guards in seven manual builders use
it: `build_idle_marker.py`, `build_members.py`, `build_profile.py`,
`build_development_profile.py`, `build_standalone_artifact.py`,
`compose_cumulative.py`, and `replace_native_winsys.py`. The standalone artifact
gate now retains an ordered tuple instead of converting the inventory to a set.

Seven focused tests pass in normal and optimized Python. They accept identical
layouts and reject reordered distinct names, duplicate-occurrence permutation,
changed duplicate placement, missing/extra/renamed members, malformed occurrence
numbers, and unordered input. Content replacement remains a separate invariant:
the layout guard deliberately does not compare member bodies or authorize any
replacement.

A fresh actual LLVM fixture compiled four tiny generic x86-64 ELF objects and
created five LLVM archives with duplicate basenames. Identical copied layout
passed; distinct-name reorder, duplicate movement and missing-member controls
failed. Swapping two same-name bodies necessarily retains their parsed occurrence
numbers; the separate per-occurrence content hashes detected both changed bodies.
This makes the layout/content boundary explicit rather than claiming that names
alone detect byte swaps. The objects were never executed and no driver was built.
Private evidence: `.local/archive-order-proof-001/result.private.json`.

The existing 44 build utility tests and 15 standalone artifact tests also pass
in both normal and optimized Python. Guard SHA-256:
`908863a5c7dc9fc1b86686d92859e433a6cd5eb099ae6df34e8d73c015a32a8a`.
Actual LLVM fixture checker SHA-256:
`7c6f6eaa080f39e11e202a31cdbf7e756552f681d377140abc407b2b00b22cb6`.
Run the actual fixture with `check_archive_member_layout.py`, explicit local
`--clang`, `--llvm-ar`, and a fresh private `--out`. Applying the new guard to
already completed archives does not require recompiling unchanged driver source;
record that post-build validation separately from the original build provenance.

During checkout, the host volume exhausted free space. The interrupted checkout
was restored from its known clean control. Explicitly authorized cleanup removed
only four closed generated archives, retaining all sources, replacement objects,
manifests and logs; the three reconstructible aggregate hashes/bytes/object hashes
are in `.local/archive-cleanup-20261023.private.json`. Original inputs, rollback
archives and current profiles were untouched. No PS5 connection, application
relink, network, CI or persistent-cache activation occurred.
