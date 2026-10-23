# A01 follow-up: fresh compiler dependency closure

Status: implemented and manually checked on PC. No PS5 connection, application
relink, profile activation, or CI execution occurred.

The captured Ninja dependency report selects affected archive members. It cannot
identify headers first introduced by a candidate. The manual member builder now
reads each actual Clang Make dependency file, copies newly discovered tracked
Mesa inputs from the immutable pin, and recompiles after recording new inputs.
At most four passes are allowed; an unstable closure fails without publishing an
output. All known input digests are checked before and after compilation.

Canonical provenance records the final dependency set, including SDK/generated
headers, and rejects conflicting contents for a canonical source path. Duplicate
archive occurrences use separate dependency files and diagnostic logs. This
preserves the A01 member-selection and A03 reproducibility controls.

Manual checks: 28 build utility cases passed both normally and under `python -O`.
They include continuations, escaped spaces/hash/colon/dollar characters, Windows
drive paths, missing files and unsupported multiple rules. A PC cross-compile of
the Q09 control plus a private unused `fenv.h` include fixture discovered the new
SDK header and stabilized in two passes for the affected sync member. All other
four selected members stabilized in one pass; unselected members were preserved.
The fixture is qualification input only and is not a runtime patch.

Archive SHA-256:
`2108e0febad910214ffcf1267b195042bfcddf478027e914bcbe70b5337b1789`.
Private local evidence is retained in `.local/a01-fresh-dependencies-001` and
`.local/a01-fresh-dependencies-result.private.json`. These host results establish
build inventory behavior, not console correctness or performance.

Rollback: select the prior builder commit for historical reproduction. New
candidate headers must retain the fresh inventory requirement; do not silently
fall back to stale dependency provenance.
