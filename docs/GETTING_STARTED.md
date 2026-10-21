# Getting started with the downstream sources

This is an English downstream reference for PS5 Vulkan Inference, derived from
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The detailed
[original upstream record](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md) is pinned at the imported commit.
Historical implementations and measurements remain attributed to that source.

## Technical scope

Start by reading the root README, upstream provenance, current status, and experiment guide. The default branch documents results; native completion patches and runners live on the explicitly linked implementation branches.

For the measured Windows path, use the pinned public PS5 SDK and compatible LLVM/Clang/lld/llvm-ar cross-tools, shader tools, Python, PowerShell, and the previously built pinned Mesa/llama libraries. The runner recipes accept explicit workspace, source, archive, and output locations; they do not install a system-wide GPU driver.

The inherited Make/Bash path documents a separate native Linux host environment and public dependency bootstrap. Do not assume its package-manager commands or host runtime choices apply unchanged to Windows. Keep fetched tools in ignored local directories and retain licenses.

Inspect git status and source pins before building. A source change needs appropriate manual compile/ABI/static checks. An English documentation change needs language/link/evidence checks, not hardware access. Never run GitHub Actions, another CI, or make ci.

Before a console test, establish one idle known owner, saved original artifacts, bounded work, full readbacks, and ordinary shutdown/restoration. Follow the specific runner contract after selecting its source branch. Host success alone does not authorize or prove native execution.

## Use in this derivative

Read [current status](VULKAN_PROBE_ACTIVE.md), the [AI specification](ps5_ai_gpu_optimization_spec.md),
and the [qualification report](experiments/submit-wait-qualification.md) before
applying this reference. Source inspection, upstream tests, host checks, and
downstream console evidence have different scopes. This documentation rewrite
changes no runtime behavior and performs no console or CI operation.

## Original topic index

The full pinned record retains the detailed procedures, dates, revisions, and
failed attempts. Selected entry points:

- [1. Install the toolchain](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#1-install-the-toolchain)
- [2. Native dependencies](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#2-native-dependencies)
- [3. Install optional packaging prerequisites](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#3-install-optional-packaging-prerequisites)
- [4. Generate the clean-room loader shim](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#4-generate-the-clean-room-loader-shim)
- [5. Choose a unique app identity](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#5-choose-a-unique-app-identity)
- [6. Check and build](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/GETTING_STARTED.md#6-check-and-build)


<!-- Stable historical section links; full original sections are in the cited source. -->
<a id="getting-started"></a>
<a id="1-install-the-toolchain"></a>
<a id="2-native-dependencies"></a>
<a id="3-install-optional-packaging-prerequisites"></a>
<a id="4-generate-the-clean-room-loader-shim"></a>
<a id="5-choose-a-unique-app-identity"></a>
<a id="6-check-and-build"></a>
