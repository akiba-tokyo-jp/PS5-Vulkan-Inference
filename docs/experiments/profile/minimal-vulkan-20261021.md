# Initial minimal Vulkan measurement record

This is an English historical guide in the unofficial downstream derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The original detailed
[branch record](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/6bd8b0b1ac2464d57abef0ba8d95eb4e8020f1bd/docs/experiments/profile/minimal-vulkan-20261021.md)
remains immutable in Git history. This documentation revision creates no new
measurement or implementation result.

## Historical scope

The original model-independent fixture established three integer cases, six warmups and 31 warm samples per case, complete readback, and bounded native lifecycle. The retained minimal-control summary is the source for its exact timings and artifact identity.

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
