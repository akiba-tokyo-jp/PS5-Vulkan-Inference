# C08: retain existing subgroup lowering

Disposition: no new subgroup/LDS optimization justified by this corpus. Existing
NIR lowering already converts relative shuffles into lane-addressed operations;
no avoidable LDS roundtrip is demonstrated. Physical PS5 LDS bank behavior and
a better reduction order are not established, and floating reductions are not
reassociated.

On 2026-10-23 actual linked NIR relative-shuffle lowering passed ten Wave32/64
XOR-shuffle shapes and a CPU evaluator checked 648 defined active-lane values.
Mask cases include full, alternating, five-lane and upper-three-lane subsets.
The generated NIR contains no shared-memory or barrier operation. Reads from
inactive source lanes are undefined by the operation and are explicitly excluded
from the oracle; this is not a claim about their numerical values. The evaluator
traverses the actual lowered graph, with a lane value defined as lane ID + 100.

Reproduce: `check_subgroup_lanes.py --host-build <configured-host-build> --out
<fresh-directory>`. Private output: `.local/c08-lanes`. This does not qualify
all subgroup operations, physical cross-lane hardware, ACO instruction counts,
non-power-of-two workgroup boundaries, GPU masks or runtime performance. Existing
lowering is the control. No new patch/profile/default, native execution, console,
application relink or CI; caches remain disabled.
