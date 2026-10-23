# A01: independent proof of the remaining completed profile archives

Verification branch: `pc-next/a01-remaining-profile-archive-proof`.
Checker control: `02897c950fdc51bd2d4742379ab73296609f9ff5`.
These are post-build read-only checks of actual completed outputs. They do not
rebuild, replace, relink or execute an archive. The [result ledger](pc-a01-remaining-profile-archive-proof.json)
records stage, archive, manifest, selected-object and checker hashes.

Both remaining profiles were built from clean downstream revision
`f8a8c2a8fd76b9879052812320141f6573d36b39`, against Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. Each stage independently uses the
original generic input archive
`149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.

| Profile | Stage | Verified archive SHA-256 |
| --- | --- | --- |
| `offline-integrated-vector-bounded` | First | `ed747c8e05e7da77a13d5129929aa11d9ff0729bcef5a96243cd362f4e4e5325` |
| `offline-integrated-vector-bounded` | Second | `0659668538b439c55622091d3025c829b4cb05a34e9f8ec92343ea880d079366` |
| `offline-integrated-vector-h3-recompute` | First | `2db474259fc2261116c331e31d650af5dd0c75c7c3efdc3d093897b0a223b480` |
| `offline-integrated-vector-h3-recompute` | Second | `29a1258365d57b7199a94b6e30c3e7e66963f90cdbab086d2d691812cd2483f2` |

## Actual archive checks

Every stage preserves the original ordered layout of 704 member occurrences.
Both bounded-profile stages have eight rebuilt occurrences. Both recomputation
stages have nine, including the additional `aco_interface.cpp.o` compiler hook. Every
selected archive body matches its actual retained compiled object and the
explicit `compiled_objects` manifest record. Every unselected member matches
the original generic archive. The actual changed set must equal the declared
changed set and remain a subset of rebuilt occurrences.

The checker uses `archive_layout.require_same_member_layout` and
`build_members.verify_compiled_replacements`. It rederives each object path from
the known completed stage directory and member key with `object_path`; recorded
atomic staging paths are not used to locate outputs. Files must remain inside
the completed stage. Archive, object, profile-manifest and stage-manifest hashes
are rechecked at verification boundaries.

Each run covers 2,816 ordered occurrences, 34 selected body comparisons and
2,782 untouched body comparisons. Normal Python and `python -O` passed with
identical evidence. Repeated checks do not increase the number of qualified
artifacts. The private wrapper's hash and public guard hashes are in the ledger.

## Relationship to earlier evidence

The [first two profile proofs](pc-a01-completed-profile-archive-proof.md) remain
unchanged historical evidence for clean source `ba2fab8`. This follow-up closes
their two pending profile names with outputs from the later clean source above.
Together the two reports cover all four development profiles, eight actual
stages and 5,632 ordered member occurrences: 66 selected body comparisons and
5,566 untouched body comparisons per verification mode. This combination does
not claim that all profiles were built from the same downstream revision.

These profile builds rebuild their declared eight or nine occurrences while
preserving the remaining input bodies. They do not constitute the separate
complete 704-unit source rebuild. Its publication requires its own evidence.
This proof also does not qualify GPU behavior, ABI/client compatibility,
numerical quality, stability or performance. All native gates still require
separate authorization. PS5 operations, native execution, deployment, application
relinking, CI and network operations were zero. Persistent caches remain disabled.
