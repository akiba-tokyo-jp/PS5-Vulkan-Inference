# C04: preserve existing per-shader subgroup and WGP decisions

Disposition: no runtime policy change justified. The pinned RADV source already
honors required subgroup size, selects Wave32 for small variable-size compute
groups, preserves wide subgroup/cooperative-matrix restrictions, and chooses
CU mode for LDS-using shaders. Fragment and restricted NGG cases also exclude
WGP. Earlier blanket wave experiments remain withdrawn; compiler compatibility
topology is not newly measured hardware.

The new manual CPU fixture extracts the actual `vk_set_subgroup_size` and
`radv_should_use_wgp_mode` definitions. On 2026-10-23 it passed 24 subgroup
metadata combinations (required 32/64 versus varying, preferred sizes and group
shapes) plus six WGP exclusion decisions. WGP uses explicit reduced records
and an LDS-size test adapter; these are source-control-flow checks, not ABI,
physical LDS or console execution tests. The separate C03 corpus actually
encodes both waves and reports their different resource limits without choosing
a winner.

Reproduce: `check_wave_policy.py --mesa-source <pin> --host-build
<configured-host-build> --out <fresh-directory>`. Accepted private output:
`.local/c04-policy-final`. Earlier exploratory full chooser harnesses failed
inside the reduced CPU fixture and remain in `.local/c04-policy*`; they do not
establish a driver defect or a passing full chooser test. The final fixture
deliberately claims only the two definitions it executes.

There is no new profile or patch. Existing subgroup requirements and CU/WGP
heuristics remain the control, caches stay disabled, and no console, deployment,
native execution or CI occurred. A future metadata-based change needs a specific
misclassification and independent numeric/resource/runtime evidence.
