# Copy and coherency range experiment

Branch: `experiment/hw-coherency-ranges`. Required barriers, mapped-memory
visibility, marker ordering, queue serialization, and resource lifetime remain
unchanged. This branch retains the common minimal readback/copy/concurrent
fixture and records why a cache-operation removal is not selected yet.

The previously observed MOSS submit-call scope was 0.033984 s in 47.777175 s,
about 0.0711%. Eliminating that particular scope could not provide the proposed
3% full-generation threshold. This does not bound all driver time: waits include
GPU execution, and current critical-path cache/copy costs are not separately
measured. A new compiler's GEMM gain is not evidence for skipping cache flushes.

The native standalone runs check full copy/GEMM readback, synchronization, and
concurrent submission using the existing visibility contract. Those successful
runs do not qualify a shortened flush range or removed dependency. No such
runtime patch is enabled or claimed as tested. See the [qualification report](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/docs/experiments/hardware-compiler-qualification.md).

Revisit only with a trace identifying redundant work on the critical path.
The candidate must then pass coherent/noncoherent mapping, offset/size/alignment
and whole-allocation boundaries, disjoint/overlapping ranges, copy-compute-CPU
readback chains, multiple host callers, and normal shutdown. Require at least
3% matched end-to-end gain or a separately justified capacity/startup benefit.
Any stale read, uncertain lifetime, or tail regression withdraws the candidate;
retain the original barrier/cache policy and normal OS close. No unsupported
DMA/queue route, manual GPU release/reset, CI, or GitHub Actions is authorized.
