# X04: Owned I/O and decompression CPU model

Control: `pc-next/x03-bounded-kernel-translation` (`9c68183`). The executable
model separates partial reads, read completion, bounded real CPU zlib decoding,
ready inputs, compute submission, and compute completion. It retains ownership
after cancellation, ambiguous completion, allocation failure, malformed input,
or compute failure. Ordinary model teardown never invokes native services.

Six tests pass in normal and optimized Python. They cover exact decoded and
transformed reference bytes, partial/incomplete/oversized reads, cancellation,
early release, allocation failure, corrupt/trailing/truncated compressed data,
bounded expansion, invalid phase order, and warm reuse without a second load
or decode. Run `python -B driver/mesa/test_pc_owned_io.py`.

Phase costs are injected integer inputs, not measured PS5 timings. The reference
sequence records load=8, decompression=7, and two compute costs=11+13, with one
decode and two compute completions. This demonstrates accounting boundaries,
not I/O overlap, hardware decompression, SSD bandwidth, or an AI speedup.

No public PS5 special-unit API is implemented or invented. Actual adoption
requires a usable public interface, measured loading bottleneck, audited
ownership/visibility, and separately authorized hardware tests. Loading gains
must be reported separately from warm shader execution. Existing application
loading, driver execution, and persistent-cache policy remain unchanged.
No PS5, network, application edit, GPU execution, or CI was used.
