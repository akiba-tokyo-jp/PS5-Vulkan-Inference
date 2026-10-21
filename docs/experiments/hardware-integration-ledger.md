# Driver integration ledger

The first H1/H3 combined candidate means the existing PS5 foundation and shared
completion-snapshot correctness fix, plus the new H1 and H3 compiler transforms.
It is not a union of every historical experimental branch. An effect observed
in a small timing loop is recorded separately from useful application speed.

| Earlier or current work | Evidence and disposition | First H1/H3 combined candidate |
| --- | --- | --- |
| Upstream PS5 Mesa/RADV/ACO port and existing PS5 workarounds | Existing foundation, credited to upstream | Retained |
| Completion snapshot correctness fix, `c18b20c` | Original deterministic model has 5 false completions in 24 schedules; fixed variants have zero, with later bounded native regressions | Included in both current control and candidate |
| Earlier idle-completion fast path, `862c5ca`, later requalified | Completed-fence hot query 350.282 ns to 34.8005 ns; MOSS 44.839066 s historical reference versus 44.839260 s candidate, no practical whole-image gain; quality/tail acceptance unresolved | Implementation retained in history/source; speed option disabled |
| `experiment/ai-profile` | Measurement/minimal-probe infrastructure, no new driver optimization patch | Reused test infrastructure, no extra speed option |
| Sixteen other original `experiment/ai-*` plans | Source inventory finds no driver patch relative to the planning baseline; projected benefits are not implemented measurements | No runtime change to enable |
| H1, `28c2121` | Half-select conversion reduction; five independent native A/B pairs and exact references; current client limits in compiler report | Enabled |
| H3 compiler arm, `605d7c2` | Conservative late LICM; five independent native A/B pairs and exact references; current client limits in compiler report | Enabled after H1 |
| H2 global wave override | Faster wave reverses with matrix shape | Existing driver policy retained |
| H4 visibility/cache and H5 persistent-cache proposals | Critical-path or cold-start benefit not established; compiler-test cache isolation is implemented | No visibility weakening or disk-cache acceleration enabled |
| Existing MOSS application optimizations | Original application objects, shaders, rank-144 adapter, mask-15 kernels, allocator and precision are retained as baseline | Preserved, not counted as new shared-driver improvements |

The [machine-readable inventory](hardware-integration-ledger.json) identifies all
19 inspected historical `experiment/ai-*` branches, their immutable inspected
tips and driver patch paths. Later documentation/test-helper commits can move
branch tips without activating a driver optimization. The planning baseline is
`3054eb1061a9e81af6e65a8703e17b2c4f8f4b23`; absence of a downstream patch does not
erase the upstream implementation inherited by the repository.

Keep every useful opt-in candidate available for future LLM clients. Each new
cumulative candidate must list its enabled components, preserve an identified
common control and qualify interactions. Do not add independent speedup
percentages or silently enable a previously unaccepted option. The
[combined guide](hardware-combined.md) describes the exact composition and the
[compiler report](hardware-compiler-qualification.md) records the current tests.
The [earlier completion report](submit-wait-qualification.md) retains its original
measurements and failed gates. CI and GitHub Actions remain prohibited.

## Follow-on cumulative integration

The cumulative profile adds cached idle completion to the first H1/H3 profile.
It has a new generic five-pair control/candidate comparison. Its source is
integrated as a selectable mechanism, judged by standalone driver benefit and
non-regression rather than whole-MOSS speed. The [current cumulative report](hardware-cumulative-idle.md)
keeps remaining tail/client limitations visible. Earlier measurements and this
table's first-combination status remain historical records.
