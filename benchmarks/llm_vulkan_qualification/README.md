# Native PS5 LLM regression fixture

This small C runner uses the public llama.cpp API at revision
`04f7226a2c12c7f382c545a6db5a034266aa53cb`. Build all llama/ggml components
against the same PS5 SDK and compatible tensor ABI. Link static llama, ggml,
ggml-vulkan, ggml-cpu and ggml-base with the selected PS5 RADV archive and the
ordinary native CRT. This fixture does not link or modify the image engine.

The separate model fixture is `stories15M-q4_0.gguf`, 19,077,344 bytes, SHA256
`66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739`.
Its immutable source is
<https://huggingface.co/ggml-org/models-moved/resolve/499bc8821c6b12b4e53c5bffcb21ec206f212d81/tinyllamas/stories15M-q4_0.gguf>.
Supply it under the title's `ai-runtime/driver-qualification/` directory after
full host digest verification and full remote readback. Model weights, raw
vectors, device addresses and authorization material must not enter Git.
Keep upstream llama.cpp/ggml MIT notices with a distributed binary.

The runner uses the same actual-owner, PID-bound permit protocol as
`../vulkan_qualification`. It requires a Vulkan GPU and a log confirming every
offloadable model layer is assigned to it. Input embedding, sampling and other
control work may use the CPU; “all layers offloaded” does not mean every
operation is GPU-only. mmap is disabled, and unavailable fork/exec debugging
paths fail with ENOSYS. These are native-runner compatibility choices, not
driver acceleration.

There are two warmup and five warm GPU repetitions of a fixed 64-token prompt
and 32 greedy decode calls in a 128-token context. Clear KV data and confirm
its position before every run; final position is 95. Preserve all 33 complete
logit vectors per round outside timing intervals in one raw F32 artifact.
Warm GPU rounds must repeat exactly. A final CPU run on the PS5 consumes the
first GPU round's exact token sequence, allowing numerical comparison at equal
contexts. This CPU run is teacher-forced and is not a generation-speed A/B arm.

Prefill includes decode, synchronization and logit retrieval. Decode wall time
also includes greedy selection, finite checks and copying vectors into already
allocated host memory. File writes/fsync and final hashing are outside both
intervals. The sum of decode-call durations is also logged, so archive/sampling
overhead can be distinguished. Record load time separately. Retrieve vectors
and logs before closing the sandbox, verify file size and compare A/B vectors
element by element rather than relying solely on their non-cryptographic FNV
checksums. Record CPU absolute/relative errors separately from exact A/B checks.

Successful finite inference, identical A/B outputs and stable KV reset on this
15M Q4_0 fixture qualify this bounded path. They do not prove performance or
quality on production multi-billion-parameter models, other quantizations,
long-context KV caches or multiple consoles. Run no learned inference on the
Windows host and invoke no CI.
