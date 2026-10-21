# Milestone 5B: inherited Vulkan-runtime record

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Phase B develops Vulkan object/runtime integration over native PS5 memory and command facilities. Its historical entries cover device creation, resources, command recording, loader behavior, and named refusal paths.

A successful runtime link or object lifecycle does not establish every Vulkan parameter combination. Native address rules, static imports, resource ownership, and completion must be proved at their own gates.

The downstream completion patch is in the shared PS5 RADV winsys, not a rewrite of this earlier runtime. Keep historical ps5vk and current RADV artifact identities separate.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [2026-09-14: B4, completion without a flip](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-14-b4-completion-without-a-flip)
- [2026-09-14: B4 follow-up, completion timing (result: console run pid 107, below)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-14-b4-follow-up-completion-timing-result-console-run-pid-107-below)
- [2026-09-15: B1, Mesa's Vulkan runtime for the PS5 and the PC](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b1-mesas-vulkan-runtime-for-the-ps5-and-the-pc)
- [2026-09-15: B2, driver skeleton](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b2-driver-skeleton)
- [2026-09-15: B3a, device memory](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b3a-device-memory)
- [2026-09-15: B3b, buffers](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b3b-buffers)
- [2026-09-15: B3c, formats and images](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b3c-formats-and-images)
- [2026-09-15: B5a, a submission without draws (result: console run pid 107, below)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b5a-a-submission-without-draws-result-console-run-pid-107-below)
- [2026-09-15: B5b, command buffers, submission, fences and semaphores (PC)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b5b-command-buffers-submission-fences-and-semaphores-pc)
- [2026-09-15: Console run pid 107, the B5a probe and the B4 timing probe](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-console-run-pid-107-the-b5a-probe-and-the-b4-timing-probe)
- [2026-09-15: B5c, the completion marker follows rendering (console run pid 108)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b5c-the-completion-marker-follows-rendering-console-run-pid-108)
- [2026-09-15: B6, graphics pipelines from SPIR-V (PC)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/M5_PHASE_B.md#2026-09-15-b6-graphics-pipelines-from-spir-v-pc)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="milestone-5-phase-b-first-end-to-end-vulkan-program"></a>
<a id="2026-09-14-b4-completion-without-a-flip"></a>
<a id="where-the-signal-came-from"></a>
<a id="what-was-built"></a>
<a id="result-on-the-console"></a>
<a id="pc-tooling-taught-from-the-recording"></a>
<a id="findings"></a>
<a id="open-questions-for-b5"></a>
<a id="2026-09-14-b4-follow-up-completion-timing-result-console-run-pid-107-below"></a>
<a id="2026-09-15-b1-mesas-vulkan-runtime-for-the-ps5-and-the-pc"></a>
<a id="where-the-sources-come-from"></a>
<a id="what-was-built-1"></a>
<a id="verification-toolscheck-vulkan-runtimesh"></a>
<a id="consequences"></a>
<a id="2026-09-15-b2-driver-skeleton"></a>
<a id="what-was-built-2"></a>
<a id="problem-found-the-sdks-pc-compiler-archive-cannot-go-into-a-shared-library"></a>
<a id="verification-toolscheck-driversh"></a>
<a id="consequences-1"></a>
<a id="2026-09-15-b3a-device-memory"></a>
<a id="what-was-built-3"></a>
<a id="verification-toolscheck-driversh-1"></a>
<a id="not-yet-known-from-the-console"></a>
<a id="2026-09-15-b3b-buffers"></a>
<a id="what-was-built-4"></a>
<a id="verification-toolscheck-driversh-2"></a>
<a id="found-while-testing"></a>
<a id="2026-09-15-b3c-formats-and-images"></a>
<a id="formats"></a>
<a id="image-storage"></a>
<a id="verification-toolscheck-driversh-3"></a>
<a id="which-format-conversion-the-ps5-build-uses"></a>
<a id="2026-09-15-b5a-a-submission-without-draws-result-console-run-pid-107-below"></a>
<a id="why"></a>
<a id="what-was-built-5"></a>
<a id="verification-on-the-pc"></a>
<a id="deployment"></a>
<a id="b5b-design-pending-the-answers"></a>
<a id="2026-09-15-b5b-command-buffers-submission-fences-and-semaphores-pc"></a>
<a id="what-was-built-6"></a>
<a id="verification-toolscheck-driversh-4"></a>
<a id="found-while-testing-1"></a>
<a id="what-only-the-console-can-show"></a>
<a id="2026-09-15-console-run-pid-107-the-b5a-probe-and-the-b4-timing-probe"></a>
<a id="per-frame"></a>
<a id="findings-1"></a>
<a id="golden-files"></a>
<a id="2026-09-15-b5c-the-completion-marker-follows-rendering-console-run-pid-108"></a>
<a id="why-1"></a>
<a id="what-was-built-7"></a>
<a id="result-klog-klog_logsklog-20260915-090031log-not-committed"></a>
<a id="conclusions"></a>
<a id="golden-files-1"></a>
<a id="2026-09-15-b6-graphics-pipelines-from-spir-v-pc"></a>
<a id="what-was-built-8"></a>
<a id="problem-found-the-compiler-archive-stubs-five-runtime-functions"></a>
<a id="problem-found-libpsbc-crashes-on-spir-v-without-an-entry-point"></a>
<a id="verification-toolscheck-driversh-test-b6_pipeline"></a>
<a id="consequences-2"></a>
<a id="2026-09-15-b7a-drawing-through-the-vulkan-api-pc"></a>
<a id="what-was-built-9"></a>
<a id="found-while-testing-2"></a>
<a id="pc-verification"></a>
<a id="what-only-the-console-can-show-b7b"></a>
<a id="2026-09-15-b7b-the-vulkan-driver-in-the-test-runner"></a>
<a id="what-was-built-10"></a>
<a id="build-and-deployment"></a>
<a id="2026-09-15-console-run-pid-121-the-first-frames-through-the-vulkan-driver"></a>
<a id="findings-2"></a>
<a id="consequences-3"></a>
<a id="2026-09-15-b8-command-streams-in-several-buffers"></a>
<a id="why-2"></a>
<a id="what-was-built-11"></a>
<a id="found-while-testing-3"></a>
<a id="pc-verification-1"></a>
<a id="2026-09-15-console-run-pid-122-several-buffers"></a>
<a id="gpu-protection-fault-hub0-vmid-system-process0-pid0x0-clientcpg6-accessread-permission0x3"></a>
<a id="reason-unmapped-page-access-protection-fault-addrva-0x0000000200029000"></a>
<a id="raw-fault-info0x00000c30-timestamp845029025999-remap-err0"></a>
<a id="findings-3"></a>
<a id="consequences-4"></a>
<a id="2026-09-18-the-reported-limits-audited-against-their-source"></a>
<a id="2026-09-18-the-commands-with-no-path-refuse-instead-of-crashing"></a>
<a id="2026-09-18-a-second-sweep-and-the-commands-it-found"></a>
<a id="2026-09-18-the-indirect-draws-and-what-present-means-for-an-entry-point"></a>
<a id="2026-09-18-events-and-pipeline-caches-and-the-wait-that-had-to-keep-time"></a>
<a id="2026-09-18-the-driver-runner-on-the-pc-and-the-case-the-console-will-run"></a>
<a id="2026-09-18-the-c2-transfers-case-and-what-a-driver-case-can-do-on-the-pc"></a>
<a id="2026-09-18-what-a-driver-draw-case-can-and-cannot-do-on-the-pc"></a>
<a id="2026-09-18-the-c7-clear-and-readback-case-and-three-of-the-cases-own-bugs"></a>
<a id="2026-09-18-why-a-drawing-driver-case-cannot-run-in-the-host-runner-measured"></a>
<a id="2026-09-18-the-driver-case-path-in-the-host-runner-and-the-indirect-draws"></a>
<a id="2026-09-18-the-format-audits-gaps-are-a-check-now-not-a-reading"></a>
<a id="2026-09-18-vkcmdexecutecommands-the-last-refusal-that-could-be-closed-offline"></a>
<a id="2026-09-18-the-c8-patch-rebased-and-what-the-pc-can-say-about-its-crash"></a>
<a id="2026-09-18-the-10-command-surface-is-an-audit-now-and-it-is-complete"></a>
<a id="2026-09-18-the-surface-audit-covers-the-exposed-extensions-too"></a>
<a id="2026-09-18-the-whole-tree-re-verified-and-the-c8-sessions-first-three-steps"></a>
<a id="2026-09-18-the-console-is-not-hiding-and-three-more-limits-are-compared"></a>
<a id="2026-09-18-the-console-batteries-are-two-so-one-crash-cannot-cost-both"></a>
<a id="2026-09-18-the-c8-crash-is-a-33-mib-heap-allocation-found-in-the-logs"></a>
<a id="2026-09-18-the-console-came-back-and-the-first-battery-passed"></a>
<a id="2026-09-18-the-c8-case-runs-on-the-console-now-and-names-where-it-differs"></a>
