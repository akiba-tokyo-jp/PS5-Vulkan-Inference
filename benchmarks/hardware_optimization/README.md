# Minimal GPU instruction and resource fixture

Implementation source and manual build/analyze/compare tools are integrated on
main and retained on
[experiment/hw-validation](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/hw-validation/benchmarks/hardware_optimization)
and the independent compiler branches. Main includes selectable shared-driver profiles.
See the [measured report](../../docs/experiments/hardware-compiler-qualification.md).

This downstream fixture reuses the native owner permit, ordinary launch/close,
uncertain-completion retention, and full-copy/concurrent tests from
`../vulkan_qualification`. It links no image engine, LLM, or model.

The common driver contains the completion snapshot correctness prerequisite;
the unadopted idle speed path remains off. The separate diagnostic Mesa patch
`0000-ps5-expose-executable-isa.patch` adds binary internal representations to
the supported pipeline executable query. It changes no generated instruction,
submission, cache flush, or synchronization. Both performance arms must contain
the same diagnostic patch.

The fixture queries capabilities, requests actual Wave32/64, sweeps 64/128/256
invocations, and captures executable statistics and machine code separately
from timing pipelines. FP16 inputs accumulate through F32 FMA. The second
shader uses synthetic signed nibbles and a fixed scale; it is an extraction
code-generation fixture, **not GGML Q4_0 or a model quality qualification**.
Odd matrix dimensions 31/33 check tails; 128/256 exercise bounded batched work.
Every result is compared with an exact integer-derived reference. The current
matrix input set does not qualify model accuracy. A separate added diagnostic
exhausts all binary16 encodings across eight multiplier/addend patterns in both
wave sizes (1,048,576 outputs per launch). It checks finite values, signed zeros,
infinities, NaN classification, and half subnormals against an independent host
reference; NaN payloads are excluded. Device float-control properties are logged.
The unchanged shader uses default execution modes. A strict IEEE reference
failure on that baseline is retained as a failed diagnostic, not silently
reclassified as a candidate pass or a universal Vulkan-conformance failure.
Older 12-case logs predate this additional gate; the analyzer records that
absence explicitly. Run `check_numeric_reference.py` with a host compiler and
fresh output directory to compare its actual reference with host `fmaf`.

Build locally with `build.ps1`, an explicit workspace, fresh output directory,
build ID, and control/candidate archive. Source snapshots and dependencies are
hashed. `driver/mesa/build_members.py` rebuilds only the patched members from
the pinned Mesa compile database and compares all archive member occurrences.
Neither helper deploys, runs the GPU, or starts CI.

Native execution requires an independently verified idle owner, persistent log,
and one-use PID permit. Save the original application first. Normal OS close is
required after the native fixture; never free retained in-flight resources,
force-kill, reset the GPU, or retry ambiguous operations. Restore the original
SELF and services after the series. Raw ISA/logs/artifacts remain private;
publish selected counts, timing statistics, digests, and failure states only.

This fixture is evidence infrastructure. Its presence or a passing build is
not an adopted speedup. New source/ISA/precision/queue changes need their own
bounded console and application gates. All CI remains prohibited.

For the separately requested combined compiler experiment, `build.ps1` accepts
`-DispatchBatch 256` (default 16). This increases each timed batch without
changing the shader, precision or input generator. Its control must use the
same batch. Analyze it as a new series; never pool it with the 16-dispatch
individual results. Five independent launch pairs remain distinct from five
warm repeats in one process. The half-encoding diagnostic still runs separately.
