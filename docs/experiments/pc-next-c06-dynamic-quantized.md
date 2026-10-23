# C06 follow-up: dynamic block unpack/scale/dot shapes

Branch `pc-next/c06-dynamic-quantized-shapes` stacks on `2d21308`. The new
manual fixture builds actual NIR with dynamic packed words, per-eight-value
F32 scales and F32 weight arguments. It decodes signed/unsigned Q4/Q8 fields,
scales, multiplies and accumulates 8/32/64 elements in a strict fixed F32 order.
These explicit synthetic block layouts are not GGML Q4_0 or any client format.

48 arms cover both waves and the existing NIR algebraic/folding/CSE/DCE sequence
off/on. Each arm checks 256 packed-byte patterns (with different whole-word XOR
patterns) and nine scales: normal signs, both zeros, both infinities, both
smallest F32 denormals, and NaN. 110,592 CPU numerical comparisons pass against
an independent host bit decoder and separately rounded multiply/add reference.
Non-NaN bits match; NaN classification matches without payload claims. The
evaluator walks the actual dynamic NIR graph using linked NIR ALU evaluation.

All 48 graphs also pass actual ACO instruction selection, CFG/IR/liveness/RA
validation, optimization, spill/scheduling, post-RA lowering, wait/NOP insertion
and host encoding. No encoded bytes execute. All have zero scratch/spills,
zero flat-scratch instructions and zero FMA/fmac/mixed-FMA instructions under
the explicit preserve/no-contract arithmetic controls. The full selector needed
two verbatim pinned AMD NIR callbacks in the host translation unit; these are
not replacements or stubs. The original link attempt with missing callbacks
remains in `.local/pc-c06-dynamic-1`.

Existing optimization makes 18 of the 24 paired encodings smaller; the signed
Q4 pairs are unchanged. Register counts in this corpus are unchanged by that
sequence. This demonstrates existing supported lowering effects, not a new
runtime rule or GPU speedup. Full records are in the JSON companion. The
synthetic argument ABI and one global output are compiler fixtures, not a
complete RADV SPIR-V or native memory-loading pipeline. Native numerical modes,
hazards, real formats and performance remain unqualified. Unsupported dot and
matrix capabilities stay excluded.

Accepted output: `.local/pc-c06-dynamic-final`. Reproduce with
`check_dynamic_quantized.py`, using the existing host NIR/ACO objects and the
same path arguments as `check_host_aco.py`. No PS5, native execution, application
change, network, CI or persistent-cache enablement.
