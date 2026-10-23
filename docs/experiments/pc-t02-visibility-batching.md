# T02 PC follow-up: cache-line coverage and frozen-publication batching

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked PC tooling.
The actual hash-verified composed `radv_ps5_cpu_flush` loop runs with exactly its
CLFLUSHOPT operation and two MFENCE calls replaced by recorders. No cache
instruction executes. Optimized and UBSan builds verify exact intersecting-line
coverage and fence placement for 65,664 offset/length combinations.

An implemented offline C candidate deduplicates line work only within a declared
frozen private-command publication, with identical owner/generation/publication,
bounded metadata, checked address arithmetic and the PS5 GPU address limit.
Every nonempty original request retains its two fences, including all-duplicate
requests. Ten thousand cohorts compare its exact footprint against actual
production-loop traces: 118,828 line operations become 59,016, with 16 fences
retained per cohort. Invalid generation is rejected before any operation.

The separate executable Python producer/consumer model checks 10,000 frozen
publication cohorts / 5,120,000 bytes against last CPU writes. Its independent
cohort has 117,309 original versus 58,336 candidate line operations and retains
160,000 fences. Nine invalid class/range cases are rejected. Imported/placed
aliases, different generations, GPU-to-CPU invalidation and non-frozen producers
are excluded. A GPU-write/poll counterexample demonstrates why marker or clock
read invalidations cannot be deduplicated across observations. These two cohort
counts are separate instruments, not measured hardware traffic or elapsed time.

The actual production paths already issue one command-range flush per submit,
one initialization publication, or one invalidation per new observation. They
provide no multi-request frozen-publication consumer for the new interface.
Consequently the candidate stays in the fixture; installing an unused API or
batching unrelated transitions would not establish a driver improvement. This
is a concrete negative integration outcome, not a blanket claim that batching
can never benefit another client. No required visibility action is removed.

[Exact results and hashes](pc-t02-visibility-batching-results.json) correspond to
`.local/pc-t02-003`; reproduce with `check_visibility_batching.py`, matching
`--composed-source`, `--clang` and a fresh private `--out`. Physical visibility,
cache-domain behavior, concurrent agents and native benefit remain unqualified.
No runtime patch, application change, console, network or CI operation occurred.
Persistent caches stay disabled; [upstream notices](../../UPSTREAM.md) remain.
