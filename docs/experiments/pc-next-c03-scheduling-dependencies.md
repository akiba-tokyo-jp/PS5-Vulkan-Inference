# C03 follow-up: dependency and memory scheduling corpus

Branch `pc-next/c03-scheduling-dependencies` stacks on C04 `1c5a7ec` with the
same unchanged pinned ACO scheduler as control. Sixty actual ACO arms cover
Wave32/64, 8/32/96 loaded values, scheduler off/on, and five shapes: independent
long live sets, dependent-address chains, interleaved ALU/load chains, ordered
volatile aliasing stores/loads, and a uniform cross-block branch with live values.
The branch case is an unconditional CFG edge, not divergent/conditional coverage.

Every arm passes ACO IR, liveness and register-allocation validators, wait handling
and host instruction encoding. A CPU evaluator traverses the actual pre-RA graph
before/after scheduling and compares both sink bits and the complete deterministic
buffer contents. It does not execute encoded GPU bytes. All sixty oracles match;
there are zero spills and zero flat-scratch instructions in this bounded corpus.
The preexisting scheduler makes six paired encodings smaller and reduces wait
instructions in two pairs. These are existing compiler effects, not new driver
speedups. Detailed records are in `pc-next-c03-scheduling-records.json`.

The extended evidence supports retaining the existing scheduler; it does not
establish optimal constants or absence of other opportunities. Conditional and
divergent CFG, wider memory models, native hazards, numerics and performance
remain separate work. No speculative scheduling override is added.

Reproduce with `check_aco_dependencies.py` and the same arguments as
`check_host_aco.py`, using existing isolated host ACO objects. Accepted private
output: `.local/pc-c03-dependencies-1`. This is manual CPU compilation/execution
only: no driver loading, PS5 access, native execution, application change,
persistent-cache enablement, network or CI.
