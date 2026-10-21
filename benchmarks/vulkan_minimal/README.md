# Minimal model-independent Vulkan fixture

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Matching source revision

`main` publishes this documentation and selected evidence. The implementation
is on `experiment/ai-submit-wait-qualification`; the measured source snapshot is
[available at its pinned revision](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/b52300a7995c40eed5763409673c8c4a024a204f/benchmarks/vulkan_minimal/main.c). Select that branch before
using the local commands below. This guide does not merge code into `main`.

## Work and timing

The fixture links PS5 RADV directly, with no MOSS, GGML, or model. It uses a
4 MiB storage buffer and unsigned `x = x*3 + 7` arithmetic with exact CPU
readback after every completed fence.

| Case | Words | Dependent dispatches per submit |
| --- | ---: | ---: |
| 0 | 4,096 | 1 |
| 1 | 4,096 | 32 |
| 2 | 1,048,576 | 1 |

Each case has six warmups and 31 warm samples: 111 validated submissions total.
The completed-fence query loop uses 10,000 calls per block, six warmups and 31
samples, adding no GPU work. It measures idle API overhead rather than an
inference speedup. Compare the same fixture version across arms.

Timed submit/wait intervals exclude recording, allocation, logging, query
retrieval, reference arithmetic, and readback. Timestamp spans include their
recorded barriers and require availability/period/valid-bit checks. A reported
unit is not independent accuracy calibration; unavailable thread CPU time must
not be treated as measured zero cost.

## Build and execution

The pinned-source `build.ps1` accepts workspace/output/build ID, RADV archive,
log/permit paths, and explicit tool overrides. It hashes inputs/outputs and
performs a manual local cross-build/static inspection only. It does not deploy,
register a title, download models, or invoke CI.

Use one ordinary registered native title. Preserve the original SELF, verify
exact owner PID/start/AppID/title/current boot and expected bytes, then publish
a unique one-use ASCII-LF `pid=<actual PID>\n` permit atomically after full
readback. Never precreate a permit or reuse a previous owner's sandbox files.
Resolve `/download0` as the live writable sandbox mount, distinct from `/app0`.

The runner waits up to 120 seconds before GPU work. A launch acceptance is not
test completion: require the final success record and full output checks.
Capture logs before ordinary OS closure removes the sandbox. Submit/wait errors
retain resources for normal title close; never automatically resubmit, force-kill,
or manually free uncertain backing. Restore the original application afterward.

## Interpretation

The source's offline summary checks all 111 samples and the complete end state.
It is not a GEMM/DRAM/inference or full-conformance benchmark. Earlier uncorrected
completion results are historical; use the shared snapshot fix on both arms of
the [extended qualification](../vulkan_qualification/README.md).
