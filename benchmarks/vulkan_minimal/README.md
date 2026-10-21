# Standalone Vulkan driver benchmark

This program links the PS5 RADV archive directly. It does not link MOSS, GGML,
stable-diffusion.cpp or a model. It uses one compute queue and a 4 MiB storage
buffer, with six warmups and 31 measured samples for each case:

| Case | Words | Dispatches per submit | Purpose |
| --- | ---: | ---: | --- |
| 0 | 4096 | 1 | Small dispatch, submit and fence overhead |
| 1 | 4096 | 32 | Dependent dispatches and compute barriers |
| 2 | 1048576 | 1 | Larger read/modify/write workload |

Version 2 additionally measures 10,000 `vkGetFenceStatus` queries per sample
on the fence already proved complete, with six warmups and 31 samples. This
adds no GPU submissions. It measures idle status-query overhead independently
of compute dispatch latency. Compare arms built from the same benchmark version.

Every element is checked against an unsigned integer CPU reference after every
successful fence, including wraparound. No logging, allocation, timestamp-query
retrieval or readback is included in the measured submit/wait interval. Host
upload, shader compilation, buffer allocation and command recording are outside
that interval. This is not a GEMM, transfer-bandwidth or inference benchmark.

GPU timestamps are recorded only when the queue reports support. They cover the
command span including barriers. Their period and valid bits are recorded, but
accuracy must be established separately. They must not be described as precise
kernel-only time. A zero thread CPU duration means unavailable. Logging between
samples and CPU cache preparation affect pacing; keep these identical in A/B runs.

## Manual build

`build.ps1` requires the local workspace containing the pinned public SDK,
compiler, shader compiler, packager and clean-room libc, and a new output folder.
It accepts explicit overrides for those paths and `-RadvArchive` for the control
or a candidate driver. All inputs and outputs are hashed into local provenance.
Use the same benchmark source and toolchain for both arms. Only the tested
driver factor may change; build IDs and unique log/permit paths may differ.

```powershell
./benchmarks/vulkan_minimal/build.ps1 `
  -WorkspaceRoot <local-workspace> -OutDir .local/vulkan-minimal/control `
  -BuildId control -LogPath /download0/vulkan-control.log `
  -GoPath /download0/vulkan-control.go
```

The script only cross-builds and inspects files. It performs no network access,
deployment, title registration or CI. Native titles must resolve ordinary
`libkernel`, not the web/sys/WebKit providers used by payloads. The bundled
public compatibility source supplies unavailable libc diagnostic helpers; its
unsupported link/readlink semantics are explicit and are not GPU optimizations.

## Console execution contract

Use the normal registered-title path. Preserve the original application bytes
and verify its hash before temporary replacement. Normally stop its services,
independently establish that no GPU title owns the device, and never overlap
titles. No model or configuration file needs changing for this probe.

The program waits up to 120 seconds without GPU calls for its build-specific
permit. Publish exactly `pid=<actual-native-PID>\n` only after independent
verification of the new PID, start time, title, full application ID and parent.
In a native sandbox `/download0` is a separate writable download mount. Resolve
its actual sandbox path while that owner is alive; it is not `/app0` or the
host's title staging directory. Capture its logs before normally closing it.
Never precreate a permit or reuse one from a previous owner. Upload a temporary
file, verify its complete contents, then rename atomically to the permit path;
otherwise the program can correctly reject a partially uploaded PID file.

Any submit or fence error keeps GPU resources alive. Do not retry that submit or
manually free uncertain resources. Normal OS title close and independent owner
absence must precede replacement or restoration. The final `END` record is
required; launch acceptance alone proves neither GPU execution nor success.
Restore the original application and its ordinary startup procedure afterwards.

Use `summarize.py --log <complete-local-log> --provenance <build-provenance>`
for offline validation and a shareable summary without paths/PIDs. It requires
all 111 correct samples and successful termination. An optional `--control`
compares supplied summaries only; it does not adopt a driver or prove inference
speedup. Raw provenance and console logs stay private.
The comparator checks the main source and generated SPIR-V header digests.
A shader text hash difference with identical generated SPIR-V is disclosed
explicitly, for example when Git changed only line endings.

## Current boundary

This branch establishes the minimal measurement instrument. Driver changes
belong on their own branches, beginning with `experiment/ai-submit-wait` when
the control establishes a measurable synchronization bottleneck. A microbench
improvement does not establish MOSS or LLM acceleration; those are subsequent
regression and performance gates with their own measured evidence.
