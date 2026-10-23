# C07 follow-up: uniformity with alias stores and barriers

Branch `pc-next/c07-alias-uniformity-proof` stacks on `82249d2`.
720 actual linked NIR-divergence/pinned-AMD-flagging cases pass. They cover
constant, workgroup-uniform, invocation-divergent and read-first-invocation
addresses; read-only/reorderable/mutable/volatile/coherent qualifiers; no
barrier, a device memory barrier, and an aliasing store followed by a barrier;
GFX7/GFX10.3 legality controls; LLVM/ACO controls; global32, SSBO32 and atomic
SSBO64 load forms. 84 cases select SMEM. All 48 aliased-store cases correctly
remain off SMEM, and 384 cases contain the explicit barrier context.

An aliasing store is paired only with mutable load metadata. Manufacturing a
NON_WRITEABLE promise for that same location would make the fixture invalid.
The pass consumes existing memory promises: this is not a new alias analysis
that derives read-only ownership, nor evidence that every uniform address may
be scalarized. Workgroup and read-first addresses exercise actual divergence
reasoning; source memory legality remains separately necessary.

Accepted output: `.local/pc-c07-alias-1`. Reproduce with
`check_uniform_alias.py` and the same path arguments as
`check_uniform_memory.py`. Existing scalar-memory policy remains the control;
this finite matrix does not rule out other legal missed selections. Actual ACO
resource results, physical cache ordering and native performance remain separate.
No PS5, native execution, network, application changes, CI or cache enablement.
