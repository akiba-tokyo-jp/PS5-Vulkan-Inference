# T01 PC follow-up: actual routes and DMA packet words

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`, stacked on the preceding
PC tooling branches. Sixteen unchanged pinned functions cover route selection,
inline update, transfer-family reachability, CP-DMA preparation, copy/fill and
idle completion. The fixture includes the actual AMD packet macros and family
definitions, preserving source notices. Compute shaders, SDMA and upload services
are explicit host doubles; CP-DMA packet construction is actual source.

Optimized and UBSan builds agree on 33,792 copy cases, 1,920 legal fill cases,
1,920 legal update cases, 14,430 decoded DMA packets, 32 transfer-family gate
cases and two idle-sync cases. Independent numeric decoding verifies opcode,
word count, source/destination, byte count, source/destination cache selection,
predicate, RAW_WAIT on the first packet and final CP_SYNC behavior. Sizes include
0/4/16/1020/1024/4092/4096/4097/8192 and both sides of the CP packet limit;
copy address residues span 0..3. Fill/update use legal four-byte alignment only.
Flags cover sparse/local memory, protected transfer copies, both queue-engine
forms and the dGPU preference as a negative control.

Generic transfer and dGPU controls are not newly exposed PS5 features. The actual
family gate returns false with the PS5 profile's absent SDMA version/queues.
The zero-byte idle packet carries CP_SYNC and clears busy state; a second idle
call emits nothing. It is retained as required synchronization. Sparse-forced
compute and zero-size ordinary routes are distinguished in the independent
oracle. Route thresholds remain 4096 and 1024 bytes.

[Selected exact inputs and results](pc-t01-route-packet-boundaries-results.json)
refer to `.local/pc-t01-002`. Run `check_transfer_routes.py` with `--mesa-source`,
the matching public-generated `--register-headers`, `--clang` and fresh `--out`.
The shared runner records commands, fixture hashes and generated-header hashes.

This proves the inspected control flow and encodings under its service contract;
it supplies no target crossover or throughput measurement. Threshold changes
still need later size/alignment and first-use/warm comparisons on PS5, including
upload cost and visibility. No runtime patch, application relink, driver loading,
console operation, network or CI occurred. Caches stay disabled. See
[upstream provenance](../../UPSTREAM.md).
