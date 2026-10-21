# Initial idle-marker experiment record

This is an English historical guide in the unofficial downstream derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The original detailed
[branch record](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/f700e09e5567260bab29700102e683bb229ce88f/docs/experiments/submit-wait/idle-marker-20261021.md)
remains immutable in Git history. This documentation revision creates no new
measurement or implementation result.

## Historical scope

The initial candidate skipped marker-cache work for already-observed idle completion. Its hot-loop improvement did not establish whole-inference acceleration. Later expanded qualification found the submitted-snapshot reconstruction race and introduced a separate correctness fix on both new arms.

The source, archive, SELF, shader, and actual console owner belong to that
original series. Host checks, native successful readbacks, hot-loop queries,
full dispatch time, and model inference are separate claims. Do not translate
one timing into another or infer a general PS5 speed multiplier.

## Retained evidence and superseding series

Adjacent JSON summaries/build records are preserved byte-for-byte. They retain
original sample counts, cache/version conditions, and artifact digests. The
full historical narrative linked above explains their original context.

Use the [new qualification report](../submit-wait-qualification.md) for the
separate fixed-control comparison, five independent launch pairs, bounded
30-minute soaks, MOSS/LLM output checks, failed CPU-reference quality gate,
tail-latency limits, and original-service restoration. Earlier uncorrected
samples are not pooled with it, and the fast path remains unadopted.

CI remains prohibited. Do not automatically relaunch old probes or restore
obsolete MOSS trial limits from a historical guide. Current exact-owner,
resource-lifetime, normal shutdown, and restoration rules still apply.
