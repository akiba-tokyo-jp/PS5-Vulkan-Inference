# Native PS5 driver qualification

This is a bounded standalone Vulkan program, independent of image generation
and LLM libraries. Use it with the completion-snapshot fix as the common
control, and that same fix plus the idle-marker fast path as the candidate.
Do not pool results with the earlier uncorrected driver experiment.

The program first runs the v2 three-case integer readback and completed-fence
hot loop. It then checks unsignaled fence timeouts at 0, 1, 1,000 and 1,000,000
ns, ordered 64 MiB copies (1/16/128/512 per submission), mixed allocation sizes
and holes, 256-square reference GEMMs, and concurrent independent compute
queues. Each queue owns its command pool, buffer, fence and submitting thread.
No fence is reset while another thread queries it. A second advertised compute
queue is required; this tests queue concurrency, not independent hardware ACEs.

GEMMs cover FP32, binary16 multiplication with FP32 accumulation when enabled,
and packed signed 8-bit inputs with I32 accumulation. The last is a portable
INT8 correctness/throughput reference, **not** an accelerated integer-dot or
matrix-instruction benchmark. Every GEMM output is compared with an exact
binary-fraction/integer CPU reference. These deliberately simple kernels do
not estimate peak GPU matrix performance. BF16 is not assumed available.

Copy readbacks compare all 16,777,216 words after each completed submission.
Bandwidth must label payload bytes separately from estimated read+write traffic.
GPU times use the reported timestamp period and valid-bit mask. Compare long
GPU spans and their slope against CPU monotonic time; flag inconsistent values
instead of treating the advertised period as external calibration.

The continuous test submits 32 dependent 4 MiB integer dispatches per queue.
It checks a strided sample every submission, all words every 256 submissions,
and all words at the end. It does not allocate GPU resources inside this loop.
Heartbeat and final submission/check counts are durable. Heap budget reports
are recorded per heap; zero usage on one heap does not mean zero total usage.
Reconcile all heaps, retained resources and the native allocator's accounting.

Build manually using `../vulkan_minimal/build.ps1` with `-SourceDirectory`
pointing here, a pinned `-RadvArchive`, and separate log/permit prefixes such as
`/download0/qualification-control-log` and
`/download0/qualification-control-permit`. No build or test invokes CI.

The title adds its actual PID and `.log`/`.go` suffixes. Before publishing the
one-use `pid=<actual PID>\n` permit, the host must verify the normal native
launch, exact owner identity, current boot/services and expected SELF bytes.
Optionally publish `seconds=<1..1800>\n` at the permit prefix plus `-PID.cfg`;
the default is two seconds. Both files require exact ASCII LF and atomic
publication after full readback. Capture logs before normal OS close removes
the sandbox. Never launch overlapping titles or automatically repeat a submit.

A submit/wait failure retains the whole resource graph for normal OS closure.
The runner never deliberately hangs the GPU, uses invalid PM4, frees uncertain
in-flight buffers or changes system firmware/settings. Its 30-minute ceiling
is a bounded stability test, not lifetime or full Vulkan conformance coverage.
