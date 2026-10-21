# Native LLM regression fixture

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Matching source revision

`main` publishes this documentation and selected evidence. The implementation
is on `experiment/ai-submit-wait-qualification`; the measured source snapshot is
[available at its pinned revision](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/b52300a7995c40eed5763409673c8c4a024a204f/benchmarks/llm_vulkan_qualification/main.c). Select that branch before
using the local commands below. This guide does not merge code into `main`.

## Fixed source and model

Use llama.cpp `04f7226a2c12c7f382c545a6db5a034266aa53cb` and ABI-matched static
llama/ggml/ggml-vulkan/ggml-cpu/ggml-base libraries. The fixture does not link
or change the image engine. Keep upstream MIT notices with any distribution.

The separate `stories15M-q4_0.gguf` fixture is 19,077,344 bytes, SHA256
`66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739`, from
[the immutable public model revision](https://huggingface.co/ggml-org/models-moved/resolve/499bc8821c6b12b4e53c5bffcb21ec206f212d81/tinyllamas/stories15M-q4_0.gguf).
Supply it under the title-root `driver-qualification/` directory after full
digest/readback checks. Preserve the protected MOSS `ai-runtime` permissions.
Do not commit model weights, vectors, private paths, or authorization material.

The public `build.ps1` takes workspace, LlamaSource/LlamaBuild, output, archive,
build ID, LogPrefix, and PermitPrefix. It checks source revision/clean state,
uses the shared native recipe with explicit Vulkan aliases/internal fault
handlers, and carries upstream licenses. It does not fetch/build the libraries,
transfer a model, launch the console, or run CI.

## Native run and placement proof

Use the same exact-owner permit protocol as the minimal fixture. Require a
real Vulkan GPU, including the PS5 UMA integrated-device type, and successful
full offload of every offloadable layer. Input embedding and control work may
still use CPU; the offload flag alone is not placement proof.

An untimed context observes matrix nodes on actual device buffer types. Require
GPU matrix work and no CPU/unknown matrix placement. The timed context disables
this callback to avoid its added synchronization. mmap is off; unavailable
fork/exec diagnostics fail explicitly. Abort/error paths persist evidence and
retain the title for ordinary OS close.

## Repetitions and complete outputs

Each arm runs two warmups and five warm GPU rounds of 64 prompt tokens and 32
greedy decode calls in context 128. Clear KV and verify its position before
each round; final position is 95. Save all 33 complete vocabulary logit vectors
per round. A final teacher-forced CPU reference on the PS5 consumes the first
GPU round's exact input token sequence for comparable contexts.

Prefill includes decode/synchronize/logit retrieval. Decode wall includes
greedy selection, finite checks, and copies into preallocated host storage.
File writes/fsync and final hashing are outside timing; log decode-call time
separately. Read back all vectors before normal closure and compare complete
values, not only FNV hashes.

## Acceptance and current limitation

Require finite and repeated-identical GPU output, exact A/B vectors/tokens,
placement/KV correctness, and the predeclared CPU limits: max absolute <=0.5,
NRMSE <=1%, cosine >=0.999. The measured series has exact 7,392,000-scalar GPU
A/B equality but NRMSE 1.159915% on both arms: the CPU-reference gate fails.
Do not relax thresholds or call this model-quality qualification passed.

The 15M fixture's timings are exploratory, one process per arm. Production-size
models, other quantizations, long KV contexts, and multiple consoles remain
unqualified. Host processing here is offline comparison, not learned inference.
See [the measured report](../../docs/experiments/submit-wait-qualification.md).
