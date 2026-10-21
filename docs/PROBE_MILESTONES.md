# Inherited hardware-probe milestones

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The original milestones progress from native service/module and Direct-memory contracts to exact rendering, resources, blending/depth, shader compilation, Vulkan runtime, and broader validation.

Each milestone has its own canary and evidence. A clear/triangle success does not prove arbitrary descriptors, compute concurrency, image layouts, or application quality. Keep known faulting cases out of default queues.

For inference-driver changes, preserve this reduction-to-minimal-probe approach: first a model-independent fixture, then timeout/concurrency/readback checks, then unchanged real-application regression. Upstream milestones are not newly completed by this fork.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Milestone 1](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md#milestone-1)
- [Milestone 2: own shaders at native 4K](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md#milestone-2-own-shaders-at-native-4k)
- [Milestone 3: GPU resources](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md#milestone-3-gpu-resources)
- [Milestone 4: render state](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md#milestone-4-render-state)
- [Test runner and console tools](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/PROBE_MILESTONES.md#test-runner-and-console-tools)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="probe-milestones-m1-m4"></a>
<a id="milestone-1"></a>
<a id="milestone-2-own-shaders-at-native-4k"></a>
<a id="milestone-3-gpu-resources"></a>
<a id="milestone-4-render-state"></a>
<a id="test-runner-and-console-tools"></a>
