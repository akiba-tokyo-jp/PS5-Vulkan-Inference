# PS5 RADV completion experiments

The pinned Mesa source is
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. This directory changes the shared
PS5 winsys used by Vulkan clients, not an image engine or model-specific GEMM.
Both patches retain the original MIT license of the modified source.

Apply `0001-ps5-validate-completion-snapshot.patch` first. It fixes reconstruction
of a GPU marker sampled across a new CPU submission. The uncorrected function
can report a wrapped, false future completion. The deterministic regression
reproduces five bad cases out of 24; both the fixed control and fixed candidate
pass all 24 and make progress on the following poll.

Then optionally apply `0001-ps5-skip-idle-marker-poll.patch`. This returns an
already observed completion when it equals the submitted snapshot. Outstanding
work still takes the normal marker flush/read path. The marker protocol,
barriers, timeout/spin policy, GPU ring ownership, memory allocator, ACO/NIR,
shader precision and GPU instruction selection are unchanged.

The optimization is experimental and opt-in. Do not adopt the earlier candidate
without the correctness fix, or infer whole-inference gains from a completed
fence hot loop. Qualify tail latency and actual applications separately.

`build_idle_marker.py` is a manual Windows cross-build helper with a historical
name. Supply one `--patch` argument for the fixed control and both arguments,
in the above order, for the candidate. It reads the exact existing Mesa compile
command, compiles a private copy of one source file, copies the original archive
and replaces one member. It never edits the vendor checkout, deploys to a console
or invokes CI. The output directory must be fresh and under this repository.

Required inputs are `--mesa-source`, `--compile-commands`, `--archive`,
`--llvm-ar`, `--out` and repeated `--patch`. The original archive digest is
`149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.
The fixed-control archive digest is
`067625939d1433f496e781fcf3f6bde83f6e2cf3c9d2a972921b2e7347d977d4`.
The fixed-plus-idle candidate digest is
`352bb02a770a68f4da5d6c834094ca6dc2f653552512cb3784ef4839bd63354a`.
The output filename remains `libvulkan_radeon.idle-marker.a` for either build;
use the manifest's patch list and digest to distinguish them.

All 704 ELF members are compared by name and occurrence, because some names
repeat. Only `winsys_ps5_radv_ps5_winsys.c.o` may differ. Application-specific
native archives can have different platform/allocator members: preserve those
members and replace this object only after proving their original winsys object
is byte-identical to the pinned baseline. Replacing an entire application's
native driver archive with the generic probe archive is not equivalent.

`check_idle_marker.py` extracts the actual control and candidate functions for
manual host checks of idle, pending, completion, concurrent submit and low-32-bit
wrap cases. `check_completion_snapshot.py` injects newer submit/marker pairs
between snapshot and marker read, comparing original and fixed sources. These
are deterministic models, not proofs of every possible execution or substitutes
for the native two-queue test in `benchmarks/vulkan_qualification`.

PS5 RADV is statically linked. Testing a driver update requires a newly linked
native title, its exact SELF digest, a verified ordinary native owner, bounded
work, durable logs and normal OS closure. No system-wide driver installer or
firmware change is provided here. Record all application and model settings
before comparing results, and restore the saved original service afterward.
