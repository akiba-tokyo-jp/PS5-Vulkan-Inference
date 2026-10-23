# M03 PC follow-up: bounded attribution and a real consumer

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked on the Q10 PC
tooling branch. No production tracker or runtime patch is enabled.

The C fixture extracts the actual pinned `radv_utrace_read_timestamp` and the
hash-verified composed `radv_ps5_bo_wait_for_idle` / `radv_ps5_cs_add_buffer`.
Optimized and UBSan builds pass five consumer cases: add-buffer records nothing;
the first timestamp waits for global submitted sequence 100; later offsets do
not wait; dropped timestamps and failed waits retain the existing behavior.
Original Valve and PS5 port notices are preserved in the generated fixture.

`pc_last_use.py` implements a bounded closed-world attribution prototype, with
primary/secondary graphs, aliases sharing physical ownership, explicit handles
and generation checks, and declared address ranges for BDA accesses. It commits
last-use sequences only after accepted submission. Unknown shader-generated
addresses, missing/stale resources, cycles and budget exhaustion use a global
bound. Ambiguous submission faults retain every resource rather than publishing
an accepted sequence. This is an executable ownership model, not an assertion
that production captures arbitrary shader-generated or descriptor addresses.

Normal and `python -O` checks match an independent generated-program expansion
for 10,000 programs / 80,000 submissions / 2,560,000 alias-release comparisons.
They cover 4,704 unknown-address fallbacks and seven negative cases. A concrete
closed-world diagnostic scenario can wait at sequence 1 while unrelated work
raises the global bound to 100. These are sequence bounds, not elapsed timings.

The negative implementation decision is precise: the real production add-buffer
path has no use ledger, and complete descriptor/secondary/raw-address coverage
is not available. Enabling a narrow tracker there would risk premature release;
enabling global fallback everywhere provides no demonstrated saving. This does
not dismiss LLMs or any other client. A client with explicit complete capture
can use this prototype as an oracle, then justify a bounded production hook.

[Exact results and hashes](pc-m03-last-use-attribution-results.json) correspond to
`.local/pc-m03-001`. Reproduce manually with `check_last_use.py`, `--mesa-source`,
`--composed-source`, `--clang` and a fresh private `--out`. The composed source
must match the recorded immutable vector/H3 snapshot. Native tracking overhead,
visibility, correctness and benefit remain unqualified. No console, application,
network or CI action occurred; persistent caches stay disabled. See
[upstream provenance](../../UPSTREAM.md).
