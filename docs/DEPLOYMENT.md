# Bounded native deployment and restoration

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

This derivative does not configure firmware, install a retail driver, register a new system title, or supply a proprietary runtime. Use an already configured homebrew environment within the owner's authorized scope.

Before replacing title files, prove the current GPU owner is idle, preserve the exact original SELF/configuration, and use ordinary shutdown. Validate the expected old artifact and complete new file readback before an atomic publication into the intended title directory.

Launch one registered title once. Verify actual PID/start identity, title/AppID, current boot/services, and exact SELF before granting a one-use permit. Never overlap GPU titles or automatically retry an ambiguous launch/submission.

Capture complete logs and output while the sandbox exists. Check source file identity, size/mtime, rotation, and restored permissions. On uncertain GPU completion, retain objects until normal title close; do not use the inherited force-kill control path.

After testing, normally close the candidate, restore the original SELF byte-for-byte, rerun its numerical admission, and verify native/gateway owner, ready state, zero jobs, and no fault retention. Disclose a cold lazy-load model state. No console operation is part of this documentation task.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Requirements](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#requirements)
- [One-command development deployment](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#one-command-development-deployment)
- [Remove the staged development copy](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#remove-the-staged-development-copy)
- [Recommended edit-test loop](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#recommended-edit-test-loop)
- [Autonomous run loop](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#autonomous-run-loop)
- [Manual build and stage](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#manual-build-and-stage)
- [Deploy a tagged-release ZIP](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#deploy-a-tagged-release-zip)
- [Smoke test](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/DEPLOYMENT.md#smoke-test)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="deployment"></a>
<a id="requirements"></a>
<a id="one-command-development-deployment"></a>
<a id="remove-the-staged-development-copy"></a>
<a id="recommended-edit-test-loop"></a>
<a id="autonomous-run-loop"></a>
<a id="manual-build-and-stage"></a>
<a id="deploy-a-tagged-release-zip"></a>
<a id="smoke-test"></a>
