# C02: bounded alternative to late invariant motion

The independent `late-licm` H3 profile remains the control. The optional
`bounded-late-licm` profile adds
`RADV_PS5_EXPERIMENT_BOUNDED_LICM=1` at the same late helper invocation, limited
to compute stages. It retains the pinned Mesa LICM implementation and its
can-reorder checks, with a smaller speculative cost domain: scalar 32/64-bit
integer add/multiply/bitwise/shift/extend operations and scalar read-only SMEM.
Vector ALU, floating ALU and integer division remain in the loop. Memory still
requires exit dominance or explicit CAN_SPECULATE; volatile and writable loads
remain excluded. This bounds individual moved operations, not a global liveness
or occupancy guarantee. No claim is made that every helper call is beneficial.

On 2026-10-23, actual linked host NIR passed 20 paired shape cases and
idempotence checks. The bounded arm moved three permitted shapes; H3 moved seven.
Both excluded non-speculatable, volatile and writable loads. The candidate
retained scalar address motion while avoiding the FP/vector/division live-range
extensions deliberately present in this corpus. The patched shader TU also
cross-compiled for the existing PS5 target.

Commands: `check_bounded_licm.py --host-build <configured-host-build> --out
<fresh-directory>`; `check_shader_patch.py` with
`0011-ps5-bounded-late-licm.patch` and the define above. Private outputs are
`.local/c02-bounded-nir` and `.local/c02-cross`.

Full-pipeline compile time, allocated registers/spills and runtime performance
are unqualified. This is a selectable conservative cost alternative, default
off, not a replacement for the previously measured H3 scope. The existing H3
measurements do not predict candidate gains. No console, GPU execution, native
link, deployment or CI was used; caches remain disabled. Roll back by selecting
`late-licm` or `control`.
