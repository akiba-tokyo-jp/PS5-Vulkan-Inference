# X06: CPU partition transport and assumed cost

Control: `pc-next/x05-shared-quality-contract` (`00c53dc`). A bounded in-memory
CPU model partitions matrix rows across workers, executes CPU worker kernels,
and gathers immutable message snapshots. Epoch, partition identity/ranges,
shape, finite values, payload digest, and duplicate consistency are checked.
Missing, stale, malformed, or conflicting replies prevent result publication;
exact duplicates are idempotent and out-of-order replies are accepted.

Six tests pass in normal and optimized Python. Two- and four-worker odd row
partitions match a separate full matrix-product reference. Other tests cover
duplicate ownership, caller mutation after acceptance, missing workers, stale
epochs, corrupted hashes, invalid node/shape, nonfinite values, unknown fields,
conflicting duplicates, and invalid cost assumptions. Run `python -B
driver/mesa/test_pc_partition_transport.py`.

The cost model assumes serialized upload/gather plus the slowest compute
partition, without overlap: `2*ceil(m/nodes)*n*k / assumed_FLOPS`, plus
`4*(m*k + nodes*k*n + m*n) / assumed_bytes_per_second + 2*nodes*latency`.
Weights are replicated; separate consoles do not form a coherent GPU heap.
For 128x128x128 on four workers, assumptions of 1e12 FLOPS, 1e9 bytes/s,
0.1ms latency versus 1e11 FLOPS, 1e8 bytes/s, 1ms latency provide explicit
optimistic/pessimistic input scenarios. They are not measured PS5 bounds.
Private output: `.local/x06pc1/cost.private.json`. Tests also show that four
workers can increase small-job latency under identical communication inputs.

This implements neither a network transport nor a distributed GPU driver.
Client partitioning, authenticated transport, real failure recovery, measured
link costs, independent output quality, and authorized hardware tests remain
required before adoption. No network, PS5, GPU execution, application edit,
persistent cache, or CI was used. Single-device Vulkan remains the rollback.
