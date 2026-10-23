# T03 PC follow-up: required zeros and private overwrite coverage

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked PC tooling.
The C fixture executes the actual composed BO constructor, stream word count
and stream-copy functions, admitted by their recorded source hashes. Optimized
and UBSan builds pass 432 size/domain/flag combinations and four constructor
failure cases. GTT and ZERO_VRAM clear exactly the logical size and publish that
range; padding stays untouched. Virtual reservations retain their separate shared
backing contract. Lost queue, metadata/allocation failure and retained physical
ownership do not publish an output BO or falsely clear it. Counts use service
doubles; they do not qualify PS5 allocation or coherency.

Ten thousand actual stream-copy cohorts verify 420,000 copied words against
independently flattened inputs and preserve untouched capacity beyond the copied
length. This exercises preamble/stream chunk copying, including empty chunks;
it is not a replacement test for full submission assembly or GPU packet validity.

The executable class-specific policy prototype permits zero avoidance only for
a retired, private command span whose entire published byte range was overwritten
in the current generation and flushed. Normal and `python -O` match zero-then-write
controls for 10,000 cycles / 1,290,142 bytes. Eleven class/state exclusions cover
ordinary GTT, ZERO_VRAM, imports, aliases, sparse/replay memory, uncovered bytes,
missing publication, unretired storage and stale/failed generations. Seventeen
partial-initialization/publication failures retain storage without exposing it.
Completion alone never establishes cleanliness. No arbitrary clean-bit cache is
inferred from retirement or a previous generation.

The required `pc-next/t03-retirement-before-write` follow-up admits exclusive
storage acquisition before the first CPU write, rather than checking retirement
only at publication. Rejected acquisition leaves all backing bytes and coverage
unchanged. A valid final publication cannot repair an earlier in-flight overwrite.

The narrowly safe policy already describes private command storage in Q06: it
is allocated through the internal Direct allocator and overwritten, rather than
passing through required-zero BO creation. Thus the new tests find zero newly
eliminable production BO clears. A runtime skip flag in the BO constructor would
weaken an existing promise without a qualifying consumer. The prototype and
actual-source comparator are committed; no such runtime patch is installed.

[Exact results and hashes](pc-t03-initialization-coverage-results.json) refer to
`.local/pc-t03-003`. Reproduce with `check_initialization_coverage.py`, matching
`--composed-source`, host `--clang` and fresh private `--out`. Native first-use
readback, failure/alias semantics and cost still need later admission. No console,
application, network or CI action occurred; required fences, zeroing, uncertain
ownership and disabled persistence remain. See [provenance](../../UPSTREAM.md).
