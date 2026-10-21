# Wave and resource policy experiment

Branch: `experiment/hw-wave-resources`. This branch provides the shared minimal
hardware fixture and an evidence-based policy decision. It does not force a
global wave size or change an application's workgroup, subgroup semantics,
tile, precision, or profile. See the [compiler qualification report](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/docs/experiments/hardware-compiler-qualification.md).

The unchanged SPIR-V matrix fixture was swept over local sizes 64/128/256 and
requested subgroup sizes 32/64. Executable properties confirmed the actual wave
sizes. Five independent alternating launch pairs for each compiler experiment
retained identical ISA/resource statistics within each arm. The common control
showed a shape-dependent reversal: at local size 64, FP16-input/F32-accumulation
128x128 took 15.505 us in Wave32 and 16.780 us in Wave64; 256x256 took 100.8425 us
and 83.4125 us, respectively. These are medians of per-launch warm medians from
the FMA series, not a physical occupancy measurement or a matrix-unit rating.

Consequently, a global Wave32 or Wave64 override is withdrawn. The runtime
matrix dimension comes from push constants, so the compiler cannot infer the
faster wave from this pipeline alone. The existing legal application-requested
subgroup policy remains available. Model-aware shape dispatch and LDS/tile
variants would be a separately labeled application/kernel experiment; they are
outside this shared-driver change.

No scratch spill or LDS allocation was observed in these shaders. Register
statistics and estimated subgroups per SIMD are compiler outputs, not measured
GPU occupancy. No scratch-removal speedup is claimed. Revisit a bounded policy
only after current real-client ISA and shape timing demonstrate a stable
predictor, with at least 5% target-kernel improvement and all reference,
subgroup, client, and tail gates passing. Preserve the original policy on any
loss. CI and GitHub Actions remain prohibited.
