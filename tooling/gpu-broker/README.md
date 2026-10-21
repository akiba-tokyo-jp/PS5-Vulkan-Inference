# Optional shared graphics broker

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

This inherited optional component lets trusted native clients use an owner's
GPU/display service. It was extracted from PS5_Proton `878c1e9`, Copyright (C)
2026 Mihawk-99, under LGPL-2.1-or-later; Mesa overlays retain MIT. It is not
the backend used to establish the downstream completion experiment's results.

## Integration contract

The client builder consumes an existing pinned RADV release archive and SDK,
recording foundation/source hashes. The owner compiles server/display/packet
code against the matching platform headers. Process creation, focus/input,
and deployment remain the consuming application's responsibility.

The `ps5_gpu_broker_start`/`ps5_gpu_broker_open` APIs establish the owner and
trusted endpoint. Clients reserve the protocol's address ranges before mapping,
bind the endpoint with `ps5_gpu_client_bind`, and retain it for their lifetime.
Each client has independent RADV state; the owner submits/presents its work.
This is a trusted-client protocol, not an untrusted GPU command sandbox.

## Lifetime requirements

Socket EOF alone never proves process death or permits freeing GPU backing.
The lifecycle token's absence check must prove the native process ended.
Drain pending fences before free; failed drains retain backing and report
device loss. The owner uses its ordinary shell-close/LoadExec lifecycle, with
the original contract for stopping after all clients close.

Keep 64-byte packet framing, allocation bounds, descriptors, endpoint transfer,
reserved addresses, and compatibility diagnostic names matched to the source.
Slot capacity is not a measured number of simultaneous renderers.

## Optional frontends and evidence

The inherited Windows WGL/Zink build produces optional Mesa DLLs from pinned
source/tools; it does not establish native PS5 EGL/OpenGL support. Wine staging
belongs to its consuming title. Historical extraction and graphics evidence
remain attributed to the [original broker record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/tooling/gpu-broker/README.md).
Visible WGL use, new console validation of this extraction, and inference-scale
multi-client concurrency are not proved by this documentation rewrite.

Host protocol checks can be selected manually for a relevant implementation
change. Do not start CI, automatically launch old probes, or use this optional
broker as evidence of true asynchronous hardware Compute.
