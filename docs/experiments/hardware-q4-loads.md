# Late invariant addressing experiment

Branch: `experiment/hw-q4-loads`. This shared RADV/NIR compiler arm addresses
repeated indexing after descriptor lowering. It does not change GGML blocks,
weight layout, predecode policy, application shaders or accumulation types.
Mesa pin: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`.

The existing compiler performs LICM before descriptor lowering. The candidate
revisits invariant code after late algebraic lowering using Mesa's existing
LICM. Pure ALU may move. Read-only scalar memory additionally needs the existing
can-reorder check and either dominance of loop exit or explicit
`ACCESS_CAN_SPECULATE`. Volatile, writable, non-SMEM and unsupported speculative
loads are excluded. No barrier, scope or descriptor capability is weakened.
It is native compute-only and default off unless compiled with
`RADV_PS5_EXPERIMENT_LATE_LICM=1`.

Actual host NIR checks passed pure-ALU movement, non-dominating-load retention,
explicitly permitted speculation, volatile/writable exclusion and idempotence.
Five alternating native A/B launch pairs passed 68,894,800 full matrix scalar
checks plus copy/fence/concurrent regressions. The added half-encoding numeric
diagnostic passed 1,048,576 outputs on the candidate and each other arm.

Actual ISA moves an invariant vector multiply outside the inner matrix loop.
Descriptor SMEM loads remain inside: no scalar-load/vectorization gain is
claimed. Static mixed-fixture code remains 348 bytes/65 instructions, with no
allocated VGPR/LDS/scratch/spill growth. Across local sizes 64/128/256 and waves
32/64 at 256x256, paired half-input GPU time improves 7.65-12.39%; synthetic
fixed-scale nibble time improves 8.83-15.88%. This shader is not a real GGML
Q4_0 or a production operator, so H3's end-to-end/Q4 adoption threshold is not
established by those results.

The small LLM preserves all 7,392,000 GPU A/B scalars exactly and retains the
same failed CPU-reference NRMSE gate (1.159915%, limit 1%). It shows no established
practical LLM speedup. The shared source is integrated as an explicit profile.
Its independent comparison stays separate; H1/H3 composition has its own controls.
The [qualification report](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/main/docs/experiments/hardware-compiler-qualification.md)
records application comparisons, selected evidence, limitations and restoration.

Reproduce manually with `build_members.py`, the exact native compile database,
common snapshot-fixed/ISA-query archive, fresh output directory,
`0001-ps5-hoist-loop-invariant-addressing.patch`, and
`--define RADV_PS5_EXPERIMENT_LATE_LICM=1`. Only `radv_shader.c.o` may differ.
`check_late_licm.py` compiles the actual filter and invokes real host NIR LICM;
it does not invoke the build graph or CI. Use identical frozen shaders and
disabled persistent caches for native A/B. A cache-enabled production release
requires a distinct verified build/cache identity. Preserve application-native
allocator/platform objects and the original rollback SELF. CI and GitHub
Actions remain prohibited.
