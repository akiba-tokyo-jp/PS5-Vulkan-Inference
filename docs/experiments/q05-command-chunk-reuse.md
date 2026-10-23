# Q05: bounded CPU recording-chunk reuse

Status: implemented; manual CPU checks passed. PS5 execution is prohibited and
no runtime speedup is qualified. Control: Q04 plus M05. The independent source
delta is `0011-ps5-bounded-command-chunk-reuse.patch`.

Reset retains at most four finished CPU chunks, with a total cap of 2 MiB per
stream. The existing current buffer remains separately owned. Best-fit selection
reuses an adequate chunk and resets its written/reserved counts. When the cache
is full it prefers larger eligible chunks without exceeding either bound.
Oversized chunks are freed normally. Allocation failure preserves the active
buffer. Destroy releases every cached and active chunk.

This cache contains CPU recording storage. Submission still copies recorded
words into independently owned queue memory before the GPU reads them; no
GPU command buffer or application BO enters this cache. Vulkan command-buffer
reset/lifetime synchronization remains the caller's responsibility. Mesa's
`vk_command_pool_trim` destroys free command buffers, which reaches the existing
winsys destroy path and drains this cache. Live command buffers keep their
bounded recording capacity.

The actual allocation/reset/recycle/destroy functions passed 10,000 repeated
record/reset cycles with zero additional warm chunk allocations and no growth
past 2 MiB. Twenty-two further lifecycle checks cover budget pressure, best fit,
allocation failure, oversized discard, metadata reset, explicit cache drain and
complete destruction. The CPU fixture uses a tracked allocator and dynarray
stub. Evidence is retained privately in `.local/q05-host-reuse-001`.
The complete five-unit winsys dependency closure also cross-compiled on PC with
fresh compiler dependency capture; unselected members were preserved. Evidence:
`.local/q05-native-compile-001`. Archive SHA-256:
`ef7d7874d425cba9e1341d2b3c40c1009fb8cfe9663f1cf0d7e248618b7a87d0`.

Later authorized standalone checks must measure recording CPU time, actual host
allocation counts and retained bytes across small/large command buffers,
secondaries, reset and pool trim, while comparing submitted bytes and readback.
Adopt only for useful recording savings without unacceptable retained memory or
any correctness regression. Roll back this patch independently to free-on-reset.
Application relinking, default activation, persistent caches and CI remain
unchanged.
