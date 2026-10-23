# A01/A03 follow-on: immutable control input snapshots

Status: implemented and manual CPU utility checks passed normally and under
`python -O`. The root integration performs the final PC cross-build; this
follow-on starts no additional driver build, GPU execution, console access or CI.

The member builder records source patches, compile database, captured dependency
report, selected compiler executable, archiver executable and Python build-tool
source inventory before preparation uses them. Patch parsing and command parsing
consume the captured bytes. `git apply` uses private copies of those captured
patches rather than rereading an externally editable patch. Tool execution uses
one explicit absolute compiler and the resolved archiver.

Content and inventory checks run before patch application, around compilation,
around archiving, at provenance capture and immediately before publication.
Provenance and patch manifests use the original captured hashes, not a new
post-build hash that could identify different inputs. A lasting modification,
deleted input or added/removed Python tool fails closed. The existing atomic
output guard retains partial artifacts and its failure marker privately.
This is a local trusted build discipline, not a claim to detect adversarial
transient changes that are restored between checks or every dynamic dependency
of a compiler process.

Forced `-include`/`-imacros` options, response files and external Clang configuration
files now fail before archive-member selection, including entries that would not
be selected. They require a future reviewed expansion/overlay plan. Existing
include-directory options remain supported; warning flags containing the word
include are not rejected. The current pinned compile database uses none of the
newly rejected mechanisms, so its selected compile semantics remain unchanged.

Mutation fixtures cover every captured role, original-byte retention, missing
files, tool inventory drift and failed-output retention. Command fixtures cover
separate/joined forced includes, precompiled forced headers, response/config files
and unsafe unselected entries. Native correctness and performance remain pending
and persistent shader/pipeline caches remain disabled.
