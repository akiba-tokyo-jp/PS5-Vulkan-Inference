# Inherited graphics request and response record

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The original record maps external application symptoms to driver requests, reproductions, patches, and acceptance evidence. Requests and response numbers belong to their batch/revision and are not unique across all history.

A useful downstream change report names the concrete trigger, previous/refined behavior, affected shared mechanism, exact artifacts, tests, and limits. Separate reported symptoms from measured causes and unfinished proposals from accepted fixes.

This derivative's current scope is reusable inference-driver behavior. The historical application requests do not authorize messaging upstream authors, launching games, or running CI.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [R6 -- closed, with a sharper dose-response than the request guessed](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r6----closed-with-a-sharper-dose-response-than-the-request-guessed)
- [R2 -- closed for the address modes, deliberately nothing else](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r2----closed-for-the-address-modes-deliberately-nothing-else)
- [R1 -- closed: cull, discard and depth bias are programmed](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r1----closed-cull-discard-and-depth-bias-are-programmed)
- [R3 -- closed at the driver's boundary, with the discriminating measurement](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r3----closed-at-the-drivers-boundary-with-the-discriminating-measurement)
- [R5 -- reworded, not tiled, with the request's own probe run](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r5----reworded-not-tiled-with-the-requests-own-probe-run)
- [R4 -- the audits now say what they cannot see](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r4----the-audits-now-say-what-they-cannot-see)
- [What is still open, stated plainly](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#what-is-still-open-stated-plainly)
- [The verification this status rests on](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#the-verification-this-status-rests-on)
- [R8 -- closed, and the clamp refused with it](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r8----closed-and-the-clamp-refused-with-it)
- [R9 -- confirmed open: push constants do not reach a shader from an application's SPIR-V](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r9----confirmed-open-push-constants-do-not-reach-a-shader-from-an-applications-spir-v)
- [R7 -- confirmed, with one correction, and route (b) chosen](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#r7----confirmed-with-one-correction-and-route-b-chosen)
- [The coverage note, and a claim of ours that was wrong](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/REQUESTS_RESPONSE.md#the-coverage-note-and-a-claim-of-ours-that-was-wrong)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="answers-to-ps5_vulkan_requestsmd"></a>
<a id="r6----closed-with-a-sharper-dose-response-than-the-request-guessed"></a>
<a id="r2----closed-for-the-address-modes-deliberately-nothing-else"></a>
<a id="r1----closed-cull-discard-and-depth-bias-are-programmed"></a>
<a id="r3----closed-at-the-drivers-boundary-with-the-discriminating-measurement"></a>
<a id="r5----reworded-not-tiled-with-the-requests-own-probe-run"></a>
<a id="r4----the-audits-now-say-what-they-cannot-see"></a>
<a id="what-is-still-open-stated-plainly"></a>
<a id="the-verification-this-status-rests-on"></a>
<a id="answers-to-ps5_vulkan_requestsv2md-r7-r9-and-the-coverage-note"></a>
<a id="r8----closed-and-the-clamp-refused-with-it"></a>
<a id="r9----confirmed-open-push-constants-do-not-reach-a-shader-from-an-applications-spir-v"></a>
<a id="r7----confirmed-with-one-correction-and-route-b-chosen"></a>
<a id="the-coverage-note-and-a-claim-of-ours-that-was-wrong"></a>
<a id="verification-for-this-batch"></a>
<a id="third-batch-r9-fixed-r7s-reconnaissance-r4s-residual"></a>
<a id="the-two-reconnaissance-answers-first"></a>
<a id="r9----closed-both-symptoms-proved"></a>
<a id="r4s-residual----closed"></a>
<a id="r7----reconnaissance-done-implementation-not-started"></a>
<a id="r7-round-0-the-three-reconnaissance-answers-before-any-code"></a>
<a id="r7-round-1-the-compiler-builds-one-layout-per-set"></a>
<a id="r7-round-1-follow-up-the-drift-is-a-standing-check-and-the-two-numbers-are-explained"></a>
<a id="the-four-items-after-r7--1-to-3-closed-4-next"></a>
<a id="step-1-mrt--reconnaissance-and-the-one-input-that-had-to-be-sourced-rather-than-guessed"></a>
<a id="step-1a--the-per-target-register-table-derived-and-validated-134e956"></a>
<a id="step-1b-second-pass--the-two-reads-both-negative-and-one-new-positive"></a>
<a id="step-1b-third-pass--the-dump-answered-and-the-register-field-it-pointed-at"></a>
<a id="r2--reconnaissance-and-it-is-smaller-than-my-own-notes-assumed"></a>
<a id="2026-09-22--r8-r6s-correction-r4-and-the-fragment-less-pipeline-vkquake-port-ps5_vulkan_requestsmd"></a>
<a id="2026-09-22--r9-specialization-constants-and-the--13-the-port-stopped-on"></a>
<a id="2026-09-22--r10-the-subpass-read-the-refusal-and-what-your-other-twenty-shaders-do"></a>
<a id="1-the-read-not-a-permanent-limit-do-not-delete-your-gammacontrast-pass"></a>
<a id="2-the-abort-is-a-refusal-now-and-it-fired-on-your-console"></a>
<a id="3-your-twenty-shaders-checked-against-this-compiler-on-the-host"></a>
<a id="the-archive"></a>
<a id="2026-09-22--vkquake-r11-named-recording-refusals-and-optional-framebuffer"></a>
<a id="2026-09-22--r11-port-result-and-r12-pitch-request"></a>
<a id="2026-09-22--r12-resumed-response"></a>
<a id="2026-09-22--r12-port-acceptance-and-r13"></a>
<a id="2026-09-22--r13-bounded-upload-metadata-response"></a>
<a id="2026-09-22--r13-port-result-and-user-cache-priority"></a>
<a id="2026-09-22--persistent-shader-cache-accepted"></a>
<a id="2026-09-22--r14-single-draw-stride-accepted"></a>
<a id="2026-09-22--r15-independent-dynamic-ubo-offsets-accepted"></a>
<a id="correction-earlier-d1-test-wrote-a-mismatched-descriptor-type"></a>
<a id="2026-09-22--r16-corrected-candidate-parked-after-contradictory-readback"></a>
<a id="2026-09-22--r16-corrected-mip-readback-accepted-pid-207"></a>
<a id="2026-09-22--r16-vkquake-consumption-pid-208"></a>
<a id="2026-09-23--r17-descriptor-arrays-accepted-pid-209"></a>
<a id="2026-09-23--r18-image-shape-identified-vkquake-pid-210"></a>
<a id="2026-09-23--r18-row-mip-layout-accepted-pid-214"></a>
<a id="2026-09-23--vkquake-consumes-r18-r19-is-32-bit-indices"></a>
<a id="2026-09-23--r19-uint32-indexed-draws-accepted-pid-216"></a>
<a id="2026-09-23--r20-corrects-the-r10-readback-diagnosis-pid-219"></a>
