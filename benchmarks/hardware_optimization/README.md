# Minimal GPU instruction and resource fixture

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
input set does not qualify arbitrary FP16 exceptional values or model accuracy.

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
