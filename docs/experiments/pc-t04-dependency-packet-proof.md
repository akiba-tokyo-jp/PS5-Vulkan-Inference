# T04 PC follow-up: actual barrier control and packet traces

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked on the seven-ID
PC tooling and required T03 retirement-admission follow-up. No runtime elision
is enabled. Original RADV, PS5-port and AMD notices remain in the fixture.

The C checker uses the actual pinned `radv_barrier`, stage-flush, cache-flush
merging and CP-DMA stage-wait functions, together with T01's actual route and
packet functions and the hash-verified composed PS5 completion encoder. It uses
real Vulkan types and original AMD packet headers. Access-to-cache classification,
image metadata/layout operations, gang services and the cache-emission backend
are explicitly controlled doubles. Thus actual barrier control flow is exercised;
the fixture does not establish complete image-cache or hardware semantics.

Optimized and UBSan builds pass 10,000 cache-merge cohorts, 10,000 complete
barrier-control cohorts and 10,064 stage/completion packet cases. Checks include
compute filtering, active-query mask clearing, empty-flush suppression, required
re-emission after new work, memory/buffer/address-range/image inputs, depth and
stencil paths, equal-family normalization, meta entry/exit and gang masks.
CP waits cover all 64 combinations of six stage bits. Completion decoding keeps
the RELEASE_MEM event/index/GCR, marker address and sequence payload exact.
Image transition and physical visibility correctness remain outside the doubles.

`pc_dependencies.py` implements a conservative adjacent-identical-barrier
candidate and an independent range/hazard oracle. Normal and `python -O` pass
10,000 ordered traces: 100,000 abstract barrier records become 50,000 without
changing the oracle's RAW/WAR/WAW ordering. Seven counterexamples reject broader
elision after intervening writes/reads, alias use, host access, part boundaries
or image transitions. Eight altered resource/range/access/stage/queue scopes fail;
three non-access boundary cases prevent merging across part, generation and host
publication changes. This is a closed-world dependency model, not Vulkan or
undocumented hardware conformance proof.

The actual-source comparison explains the negative runtime decision: current
flush-bit accumulation already merges the duplicate actions at a common point;
the second empty emission produces no cache operation, and idle DMA waits already
use busy-state suppression. After intervening work the same bits must emit again.
No additional production packet saving was proved. Applying the abstract record
deduper as a new runtime rule would add metadata without a demonstrated saving
and would require complete image/alias/secondary/multipart attribution. The
candidate therefore remains a tested prototype; required actions stay intact.

The first fixture attempts exposed unused recorder outputs under `-Werror`.
The final fixture asserts those cache-bit/delayed-event records rather than
disabling the diagnostics. [Exact results and hashes](pc-t04-dependency-packet-proof-results.json)
refer to `.local/pc-t04-003`. Run `check_dependency_packets.py` with pinned
`--mesa-source`, matching `--composed-source`, public-generated
`--register-headers`, host `--clang` and fresh private `--out`.

No driver library, application, console, network or CI operation occurred.
Native visibility, image metadata, scheduling, readback and benefit require
separate admission. Persistence remains disabled. See
[upstream provenance](../../UPSTREAM.md).
