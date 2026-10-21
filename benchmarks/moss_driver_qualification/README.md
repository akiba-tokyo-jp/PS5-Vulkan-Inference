# External MOSS driver regression

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Matching source revision

`main` publishes this documentation and selected evidence. The implementation
is on `experiment/ai-submit-wait-qualification`; the measured source snapshot is
[available at its pinned revision](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/b52300a7995c40eed5763409673c8c4a024a204f/benchmarks/moss_driver_qualification/compare.py). Select that branch before
using the local commands below. This guide does not merge code into `main`.

MOSS is a separate application. First reproduce its original SELF from fixed
objects/libraries, then replace only the qualified shared winsys member. Keep
all native allocator/platform members, 10 GiB owned Direct pool, six runtime
providers, 24 initialization slots, precision, and application shaders intact.

## Fixed generation fixture

Use MOSS-Image, 1024x1024, four Euler steps, CFG 1, flow-shift request 5, retained
sigmas `[1,.910,.717,.024,0]` without a second shift, seed 20261020, the same
private prompt, and rank-144 adapter composition. Retain F16 storage and F32
accumulation. Run one initial plus five warm generations per arm, no automatic
POST retries, with the deployed unlimited-service contract unchanged.

The existing matched warm result is 44.839066 s. WAI/SDXL's 117.600-second,
20-step/ControlNet record is a different workload and cannot be the control.
Historical application-kernel improvements are not new driver gains.

## Collection and offline comparison

Use ordinary owner-verified launch, original admission checks, authenticated API
requests, full native/received PNG retrieval, idle health checks, and normal
shutdown. The comparator itself makes no network request or console operation.
Provide control/candidate directories, complete engine captures, and a fresh
output JSON through its explicit command arguments.

Check all PNG CRCs, bounded IDAT decoding, and full lossless scanlines. Require
all six generation records per arm: four actual steps/finite DiT outputs,
finite VAE output, 672 Q4/F32 and zero Q4/F16/invalid accumulations, 504 applied
and zero skipped LoRA tensors, no nonfinite values/fault retention, and released
CPU text-weight shared Direct backing.

The existing engine rotates at 16 MiB to `engine.jsonl.previous`. Tail-only
capture is rejected. If rotation occurs, preserve both full segments with file
identity/size/mtime and permission-restoration checks. Prove the earlier segment
begins with the saved startup capture, establish order and owner history, and
match all generation times to API receipts before constructing a contiguous
offline input. Historical-file capture also needs the former owner's close
receipt and the exact current owner.

## Interpretation and restoration

Reservation, current use, high-water mark, free bytes, largest extent, and CPU
RSS are different; mapped Direct memory overlaps CPU process accounting. Do not
add them or label an owned-pool value a physical VRAM counter. Short stable
warm use is not a lifetime leak guarantee.

One process per arm with five warm images gives regression and exploratory
timings. The measured candidate has identical images and no practical speedup.
Restore the original SELF even if a gate fails, rerun original admission, and
verify actual owners, ready/idle services, and no fault retention. Keep raw
prompts, images, credentials, logs, and model weights private; run no CI.

## Hardware compiler comparisons

For the follow-on hardware compiler series, preserve the snapshot-fixed native
control and replace only its matching `radv_shader.c.o`, keeping all original
application objects and native allocator/physical-device/platform members.
H1 and H3 have separate source branches and results; `experiment/hw-combined`
composes them under both guards with a fresh matched control. No model, shader,
precision, sampler, memory or cache policy is changed in the same comparison.

The [compiler report](../../docs/experiments/hardware-compiler-qualification.md)
compares the measured client times with the existing 44.839066 s observation,
checks full images/counters and records final original-service restoration.
Keep different controls and dispatch-batch series separate. An absent MOSS
gain does not reject the compiler options for other LLM/generated-code patterns.
The code stays opt-in pending client/quality/tail qualification. No CI is allowed.
