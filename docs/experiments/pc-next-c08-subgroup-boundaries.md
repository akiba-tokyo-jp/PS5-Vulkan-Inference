# C08 follow-up: masks and partial workgroups

Branch `pc-next/c08-partial-subgroup-boundaries` stacks on `abf82dc`.
Actual linked NIR relative-shuffle lowering passes 546 shapes: XOR/up/down,
Wave32/64, deltas 1/2/8/16/31/32/63, and workgroup sizes
1/5/16/31/32/33/48/63/64/65/96/127/128. The CPU oracle walks the actual lowered
graph for 924 full/partial subgroups with full, alternating, first-five and
last-three participating-lane masks, constrained to each subgroup's real active
size. Input values include the workgroup-relative invocation index, so subgroup
boundaries cannot accidentally reuse the preceding group's values.

25,514 defined active-lane values match. 26,062 participating-destination cases
with an out-of-range/inactive source are explicitly excluded as undefined.
No shared-memory/barrier operations appear in any lowered graph. The finite
oracle does not assign invented values to undefined lanes, execute hardware
masks, validate all subgroup operations, or reassociate floating reductions.

Accepted output: `.local/pc-c08-boundaries-1`. Reproduce with
`check_subgroup_boundaries.py` and existing host NIR inputs. Existing lowering
remains the control. ACO cross-lane instruction selection/resource results,
physical LDS banks, numeric hazards and runtime benefit remain separate. No
PS5, native execution, network, application changes, CI or cache enablement.
