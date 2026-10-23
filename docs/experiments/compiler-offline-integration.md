# Compiler candidate integration and controls, 2026-10-23

The [structured ledger](compiler-offline-ledger-20261023.json) records every
assigned C01-C09/C12 disposition, independent branch/commit, checks, artifacts
and remaining qualification. Two optional compiler changes were implemented:
vector half-select folding and a bounded alternative to general late LICM.
The other proposed runtime changes lack a demonstrated missing rule or better
tradeoff; maintained actual NIR/ACO/host-encoding corpora now test their retained
implementations. They are not counted as newly achieved runtime optimizations.

All original H1/H3, combined and cumulative-idle profiles remain unchanged.
The new profile compositions preserve the completion-snapshot prerequisite and
keep cached idle completion explicit:

| Profile | Compiler patch | Defines / behavior |
| --- | --- | --- |
| `vector-fma` | 0010 | Vector-select define; scalar H1 contract included |
| `bounded-late-licm` | 0011 | Bounded-LICM define; existing H3 is the control |
| `vector-bounded` | 0012 | Vector + bounded LICM, no idle speed path |
| `cumulative-vector-bounded-idle` | 0012 | Same compiler plus retained idle path |
| `cumulative-vector-licm-idle` | 0013 | Vector + exact existing H3 plus retained idle path |

Patch 0012 uses `RADV_PS5_EXPERIMENT_FP16_VECTOR_SELECT=1` and
`RADV_PS5_EXPERIMENT_BOUNDED_LICM=1`. Patch 0013 uses the same vector define and
`RADV_PS5_EXPERIMENT_LATE_LICM=1`. Generate them with
`make_compiler_patch.py --kind vector-bounded` or `--kind vector-licm`. Their
replacement helpers/invocations compose over the pristine Mesa pin and avoid
overlapping insertion hunks. Do not apply 0010 and 0011 independently to the
same source and assume a clean composition. Do not run both general H3 and the
bounded alternative and claim the latter bounds H3's speculation. Preserve
`cumulative-idle` as the old accepted common control.

Both combined shader TUs cross-compiled for the existing PS5 target with the
declared defines. Private artifacts: `.local/compiler-combined-cross` and
`.local/compiler-vector-h3-cross`. The final C01 corpus also adds actual vector
conditions: 36 structural cases, 408 replacement-graph channel values and
131072 exhaustive host half encoding/condition cases. Earlier per-candidate
reports retain their original bounded observations. Final NIR private output:
`.local/c01-vector-condition-final`.

These profiles can be composed with independently reviewed runtime queue/memory
patches by the integrator. No native library was loaded, no console was
contacted, no application relinked/deployed and no CI run. Persistent shader and
pipeline caches stay disabled; the existing manifest explicitly marks production
cache identity as unqualified. The new source is selectable and default off.
No speedup, broad model-quality acceptance, physical topology or new opcode
support is claimed. Historical failed LLM quality, negative opcodes and unresolved
tail/lifetime intervals remain unchanged.
