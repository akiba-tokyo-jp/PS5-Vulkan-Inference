# Inherited Vulkan version roadmap

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

The original roadmap separates a Mesa/RADV port from the earlier ps5vk implementation and associates Vulkan-version requirements with implementation owners and test evidence. It is an upstream development plan at the imported revision.

A device can advertise a Vulkan version without this derivative having completed certification or every CTS case. Preserve conformance metadata truthfully and distinguish unsupported hardware features from port gaps.

This fork's current driver experiment concerns completion handling. It does not raise a Vulkan version, enable new features, or rerun the original full conformance campaign. See current status and CTS evidence boundaries.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [Where the driver stands](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#where-the-driver-stands)
- [What Vulkan 1.4 requires](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#what-vulkan-14-requires)
- [The choice](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#the-choice)
- [Phase 0: the spike (go or no-go)](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#phase-0-the-spike-go-or-no-go)
- [Phase 1: RADV on the console](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#phase-1-radv-on-the-console)
- [Phase 2: the CTS on the console](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#phase-2-the-cts-on-the-console)
- [Phase 3: the version climb](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#phase-3-the-version-climb)
- [Phase 4: closure](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#phase-4-closure)
- [Beyond the required set](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#beyond-the-required-set)
- [Risks](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#risks)
- [If the spike says no: route A's order](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_1_4_PLAN.md#if-the-spike-says-no-route-as-order)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="vulkan-14-and-a-clean-cts-the-plan"></a>
<a id="where-the-driver-stands"></a>
<a id="what-the-cts-will-find-in-todays-claim"></a>
<a id="what-vulkan-14-requires"></a>
<a id="the-choice"></a>
<a id="phase-0-the-spike-go-or-no-go"></a>
<a id="phase-1-radv-on-the-console"></a>
<a id="phase-2-the-cts-on-the-console"></a>
<a id="phase-3-the-version-climb"></a>
<a id="phase-4-closure"></a>
<a id="beyond-the-required-set"></a>
<a id="risks"></a>
<a id="if-the-spike-says-no-route-as-order"></a>
