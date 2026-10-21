# Extended native Vulkan qualification

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Matching source revision

`main` publishes this documentation and selected evidence. The implementation
is on `experiment/ai-submit-wait-qualification`; the measured source snapshot is
[available at its pinned revision](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/b52300a7995c40eed5763409673c8c4a024a204f/benchmarks/vulkan_qualification/main.c). Select that branch before
using the local commands below. This guide does not merge code into `main`.

The control contains the submitted-snapshot correctness fix. The candidate
contains the same fix plus the optional cached-idle return. Do not pool this
series with the original uncorrected completion experiment.

## Per-launch coverage

| Check | Work and reference |
| --- | --- |
| Integer dispatch | Three minimal cases, 111 submissions, full exact readback |
| Completed fence | 37 blocks of 10,000 queries, no added GPU work |
| Timeout | Unsignaled fence at 0/1/1,000/1,000,000 ns must return VK_TIMEOUT |
| Copy | 64 MiB x1/16/128/512; two warmup/five warm each; full buffer readback |
| Allocation | 24 mixed blocks, 12 holes refilled, checked and released |
| Reference GEMM | 256-square FP32, FP16-multiply/F32-accumulate, packed INT8/I32; 21 full exact readbacks |
| Concurrent producers | Two CPU threads/queues with separate buffers, pools, and fences |

The INT8 kernel is portable packed arithmetic, not accelerated integer dot.
These simple GEMMs do not estimate hardware peak. BF16/cooperative matrix is
not assumed. Keep every heap's budget and usage; a zero host heap is not zero
device use. Copy payload rate and estimated read+write traffic are separate
from actual DRAM-counter bandwidth.

## Bounded continuous work

Each producer submits 32 dependent 4 MiB dispatches, checks strided data every
submission, all words every 256 submissions, and all words at the end. The
loop allocates no GPU resources. Logical queues use the current serialized
graphics-ring implementation; this is concurrent API use, not true ACE overlap.

The optional configuration file at the permit prefix plus `-PID.cfg` contains
exact ASCII-LF `seconds=<1..1800>\n`; default duration is two seconds. Capture
heartbeats and final submission/check/error/pending counts. The 30-minute
ceiling is a bounded test, not lifetime qualification.

## Reproduction contract

Use the shared minimal `build.ps1` on the source branch with this directory as
`-SourceDirectory`, the pinned archive, and separate log/permit prefixes.
The program appends actual PID and suffixes. The same exact-owner/one-use permit,
atomic publication, normal close, and original-SELF restoration rules apply.
Never reset a fence while another thread queries it or release uncertain work.

Read GPU timestamps after proven fences; validate their unit/bits and long-copy
consistency against CPU monotonic spans. Internal agreement is not external
oscillator calibration. Retain tail samples rather than discarding them.

The offline `summarize.py` requires five independent A/B launch pairs, declared
pair order, complete success logs, and optional paired 1800-second soaks. It
does not launch hardware or CI. The [qualification report](../../docs/experiments/submit-wait-qualification.md)
contains actual results and acceptance failures.
