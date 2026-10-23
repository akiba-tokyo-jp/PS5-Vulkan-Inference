# A01: independent proof of completed profile archive contents

This post-build verification has its own branch,
`pc-next/a01-completed-profile-archive-proof`, with clean checker control
`a14c69aa2d57381dc2ae2446417f19c8b667f034`. It checks existing outputs without
rebuilding, replacing, relinking or executing them. The machine-readable
[evidence](pc-a01-completed-profile-archive-proof.json) records every selected
object's SHA-256 and size, each manifest and archive identity, and checker hashes.

The first two completed development profiles were built from clean downstream
revision `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3`, against Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. Their generic input archive SHA-256
is `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.
The checker revision is later than the build revision: this report does not
retroactively claim that the new guards ran during those original builds.

| Profile | Stage | Verified archive SHA-256 |
| --- | --- | --- |
| `offline-integrated-control` | First | `e0c2d07fdb9840bb744c9a20678346cc963c18acd9eeb0d827fb3cfa2eee34ca` |
| `offline-integrated-control` | Second | `2cc8e1e8959905c1c0af4ca54582dba3a5f3b89c55353562d87640b0c49bbc18` |
| `offline-integrated-vector-h3` | First | `e0c9bc6be5366b029e5f09d4193918d968de3710497562dabe0970770352cef2` |
| `offline-integrated-vector-h3` | Second | `427a915f26d89cf3a6b9346c2888dd759fb517f94efcbf5a3babf011253812c8` |

## Checks performed

Each of the four actual archives preserved all 704 original member occurrences
in order. All eight selected occurrences matched the retained compiled object
body, and all 696 unselected occurrences matched the immutable input archive.
The actual changed set matched the stage manifest. Both stages of each profile
start from that original archive; the comparison does not substitute the first
stage as the second stage's base.

The checker derives object paths from the completed stage directory and member
key, using `build_members.object_path`. It never trusts stale atomic staging paths
in recorded command lines. Objects must be regular retained files inside their
known completed stage. `archive_layout.require_same_member_layout` checks ordered
name/occurrence identity; `build_members.verify_compiled_replacements` checks every
selected body, including a rebuilt object that happens to be byte-identical.
The separate original-member comparison rejects every unselected body change.

Normal Python and `python -O` both passed with identical evidence. Each run
checked 2,816 ordered occurrences across four stages, 32 selected object bodies
and 2,784 untouched bodies. Repeating the checks does not increase the number
of distinct artifacts qualified.

The private wrapper pins the actual input, profile/stage manifests, archive and
selected object hashes and rechecks their boundaries. It invokes no compiler,
archiver, target executable or service. Its hash is retained in the JSON. The
public guards and their focused negative fixtures are preserved in
[the order-guard report](pc-a01-archive-member-order.md) and
[the object-shard report](pc-a01-object-shards.md).

## Scope and remaining gates

These four stages rebuild eight objects each. They are not a fresh compilation
of all 704 source units. The separately coordinated full rebuild and the last
two development profiles require their own completed evidence; interrupted or
disk-full attempts do not become successful builds through this check.

This report establishes archive layout and selected/untouched body integrity.
It does not requalify every original build input, compiler policy, ABI, linked
application, GPU result, stability or performance. PS5 access, deployment,
application relinking and CI were zero. Persistent caches remain disabled.

The independent static review of the new full-build coordinator identified
publication binding gaps for the verified archive digest and copied source
inventory. Corrections carried on `af85994` and integrated as
`c40402bcd9e63d6d7fab509a42161816a41cfa7a` retain the digest of the parsed archive
and recheck exact copied source inventory/content through publication. Re-reading
those fixes found no further concrete blocker within that review's scope.
Coordinator execution and its unit-test results belong to its own report.
