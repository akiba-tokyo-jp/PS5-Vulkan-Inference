# M05 checked allocation and command sizes

This independent source experiment uses Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0` with runtime patches 0001 through
0007 as its common Q09 control. The upstream implementation is credited in
[UPSTREAM.md](../../UPSTREAM.md); its notices remain in extracted test sources.
Patch [0008](../../driver/mesa/patches/0008-ps5-checked-memory-and-command-sizes.patch)
adds checked page rounding before either platform allocates or narrows granule
counts. Existing alignment normalization, zero-size handling, replay placement,
address windows and allocation error selection remain in place.

Command growth rejects unrepresentable total word counts before allocation.
Preamble, per-unit and total submission counts stay 64-bit until the checked
32-bit ring claim. The per-unit widening is required in addition to the initial
draft's aggregate checks. This change is shared-driver validation, with no
application identity or numerical policy.

The manual [actual-function CPU checker](../../driver/mesa/check_memory_sizes.py)
passed 200,000 alignment property cases and 21 declared boundary cases,
including UINT64_MAX addition/rounding, the 4 GiB window, exhausted 32-bit
command growth and two UINT32_MAX stream totals. Invalid growth performs no
allocation. The exact candidate also cross-compiled four existing PS5 winsys
translation units on the PC using the Q09 manifest commands with only source
and output paths redirected. That is compile-only evidence, not PS5 execution.
Private generated C, compiler commands, objects and logs are retained under
`.local/m05-cpu-001` and `.local/m05-native-compile-002` in the experiment
worktree. The first compile attempt failed before compilation because a saved
manifest recorded its former staging path; the corrected replay resolves that
path without changing source or compiler options.

No console connection, driver loading, deployment, native run or CI occurred.
Persistent caches remain disabled. Native correctness, performance and client
quality are pending owner-authorized qualification. Q04/Q05 command redesigns
must preserve these widened counts and early growth guard when composing.
