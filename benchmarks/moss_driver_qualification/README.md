# External MOSS driver regression

MOSS is an existing separate application. Do not change its source or reuse an
application-specific archive as a generic driver. Reproduce the original SELF
from its immutable app objects and libraries first; then preserve every native
platform/allocator member while replacing only the qualified winsys object.
Verify the original and both resulting archive members and all SELF digests.

Keep the existing 10 GiB owned Direct pool, runtime providers, initialization
slots, kernel/fusion gates, Q4/F32 accumulation and F16 LoRA storage unchanged.
The 2026-10-21 fixture uses MOSS-Image, 1024-square output, four Euler steps,
CFG 1, flow-shift request 5, the retained `[1,.910,.717,.024,0]` sigma sequence,
seed 20261020, the same prompt and selected rank-144 adapter composition.
There are one initial and five warm generations per arm. Do not compare these
times with historical WAI-Illustrious-SDXL, ControlNet, 20-step measurements.

Use the existing owner's ordinary launch, admission, API request, durable
engine capture and normal shutdown procedures. This repository's comparator
does not launch an application, send a request or handle authorization material.
Run no inference on the Windows host and no CI. Keep raw requests, prompts,
images, credentials and raw engine logs private.

`compare.py` reads `--control-dir`, `--candidate-dir`, `--control-engine`,
`--candidate-engine` and writes a new `--out` JSON. Directories contain the
existing service benchmark's `summary.private.json` and six numbered PNGs.
Capture the complete current-session engine log after the benchmark, before
closing its sandbox. The comparator checks GPU/DiT/VAE completion, exactly
672 Q4/F32 and zero Q4/F16 accumulation recordings, 504 applied LoRA tensors,
finite output, released CPU text weights and no fault-retained Direct pool.
It validates every PNG CRC and bounded IDAT stream and compares full lossless
scanlines; selected metrics only enter its shareable JSON.

The existing engine rotates at 16 MiB into `engine.jsonl.previous`. Retain
both segments when needed: the comparator requires the session's configuration
and all six generation records and rejects a tail-only capture. Verify full
source identity/size/mtime and restored permissions, the earlier segment's
exact startup-capture prefix, segment order and all generation times against
API receipts before constructing an offline contiguous input. Historical-file
capture also needs the closed former owner receipt and the current exact owner.

Pool reservation, current use and peak use are different quantities. The owned
pool can include CPU text weights, and process peak RSS can overlap mapped
Direct memory; do not add them or label their sum physical VRAM consumption.
Report warm current-pool variation as observed, without inferring a lifetime
leak guarantee from a short repeat. One process per arm gives compatibility
and exploratory application timings, not independent multi-process performance
confidence. Restore the original SELF and verify all original admission gates,
native/gateway readiness and idle queues after both tests, including failures.
