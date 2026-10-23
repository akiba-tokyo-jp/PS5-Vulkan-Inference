# M07 PC follow-up: ordered sparse transactions and opaque coalescing

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked on the Q10/M03
PC tooling. This branch contains executable prototypes, not a production sparse
mapping change. Required wait-before-map, alias and failed-owner retention remain.

The C fixture executes unchanged pinned buffer and opaque-image bind functions
with a page-map service double, then an offline opaque coalescer. Ten thousand
generated cohorts produce identical final maps. Existing buffer coalescing also
matches. The opaque candidate merges only adjacent ranges with identical memory,
contiguous backing offsets and zero flags; metadata/unknown flags, gaps, changed
memory and overlaps retain boundaries. It checks arithmetic before combining.
Opaque service calls fall from 160,000 to 51,721 in this synthetic cohort. Sixteen
actual opaque-bind failure cases verify immediate error propagation and prefix
termination. These counts establish host work reduction, not target performance.

The independent Python transaction engine journals each previous page before a
possibly side-effecting map call, restores in reverse order and models a mapper
that changes a page before returning failure. Complete plans are validated before
any change. Normal and `python -O` agree on 4,000 successful oracle comparisons,
48,000 partial-failure exact rollbacks, 3,120 failed-rollback retention cases and
three invalid-plan atomic rejections. Overlapping binds restore the exact prior
intermediate mappings. Failed rollback faults the mapping, retains old and new
physical owners and forbids subsequent use; it never claims a restored map.

The negative admission result matters: production has no prior-map journal and
the public mapping contract does not promise rollback service success. Changing
call grouping can change the failure prefix. Therefore the C candidate remains
in the CPU fixture and is not emitted as an activatable runtime patch. The model
is not evidence of PS5 page-table/alias coherency or universally atomic mapping.
A specific sparse client and admitted transactional backend are still required.

[Exact results and hashes](pc-m07-sparse-transactions-results.json) refer to
`.local/pc-m07-002`. Run `check_sparse_transactions.py` manually with the pinned
`--mesa-source`, matching host `--clang` and fresh private `--out`. Original
RADV notices remain in the fixture. No GPU, console, application, network or CI
operation occurred; persistence stays disabled. See
[upstream provenance](../../UPSTREAM.md).
