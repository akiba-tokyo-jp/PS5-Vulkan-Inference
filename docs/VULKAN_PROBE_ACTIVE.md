# Current downstream status

This page describes PS5 Vulkan Inference, the derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The imported
upstream active page is [historical context](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_PROBE_ACTIVE.md),
not this fork's task queue.

## Shared completion work

The correctness branch rechecks the submitted sequence around marker sampling.
The qualification branch adds an optional cached-completion return for an idle
queue. Both use the same correctness fix and pinned Mesa source.

Five independent standalone A/B pairs and two 30-minute soaks completed. Integer,
copy, and reference GEMM readbacks passed. MOSS's 12 images were identical and
warm pool use remained constant. Its candidate median, 44.839260 seconds, is
effectively unchanged from the existing 44.839066-second measurement.

The small LLM's complete GPU A/B logits match. Its CPU-reference NRMSE is
1.159915%, failing the predeclared 1% limit identically on both arms. A p95
outlier also prevents a strict tail non-regression claim. The idle fast path
is default off and unadopted. See the [full qualification report](experiments/submit-wait-qualification.md).

## Restored environment

The original MOSS SELF was restored and read back byte-for-byte. Its startup
numerical admission passed; native and gateway services were ready with zero
queued/running jobs and no fault retention. The process was freshly restarted,
with model weights not loaded and health `gpu_verified=false` in that initial
state. First generation will reload weights.

## Documentation maintenance

The current task rewrites maintained documentation in English, attributes the
upstream foundation, and distinguishes source branches and evidence. It does
not modify driver code, start console jobs, or repeat benchmarks. GitHub Actions
and all other CI remain prohibited.

## Remaining qualifications

Full CTS for these artifacts, production-size LLMs, long contexts, other console
revisions/firmware, multi-console execution, and lifetime stability are unproved.
Other catalog branches remain plans unless their own implementation/evidence
says otherwise. Future work requires its own scoped experiment and acceptance.
