# C04 follow-up: execute the complete subgroup chooser on PC

Control: combined source `197d11e11c34ccb47d018455af71cdabd6c7c57f`;
Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0`.
Branch: `pc-next/c04-full-chooser`.

The new manual harness executes verbatim `get_required_subgroup_size`,
`vk_set_subgroup_size` and the complete `radv_shader_choose_subgroup_size`.
It includes the real pinned RADV records and calls the linked NIR information
gatherer. No chooser branch, gather call or required-size pNext lookup is stubbed.

The accepted run passed 2,496 cases: 2,432 compute cases and 64 cases across
vertex, tessellation, geometry, fragment, task, mesh and ray-generation stages.
Compute covers local sizes 1/16/31/32/33/48/64/65/96/128, required sizes,
varying/full requests, SPIR-V 1.5/1.6, implicit-varying suppression, both default
waves, wide subgroup instructions, cooperative-matrix metadata, and ray-query
variable metadata. Full-subgroup cases use divisible workgroup sizes. The query
variable is metadata plumbing, not an executable ray-query program. Both actual
wave sizes and reported API subgroup sizes are checked separately. Geometry's
intentionally different minimum size is preserved.

The original accepted host run explicitly used `-fno-strict-aliasing`. An earlier
evolving fixture reported API size 64 for required-32; that failed attempt is
retained in `.local/pc-c04-full-5`. The subsequent controlled
[translation-unit matrix](pc-next-c04-aliasing-boundary.md) did not reproduce a
strict-aliasing failure and removes that flag from the maintained checker.
The earlier attribution is not established: no required flag or production
defect is claimed. Other retained attempts record missing
generated-header/prototype/validator dependencies and an incorrect fixture
assumption that setting `ray_queries` survives the real gatherer. The corrected
fixture creates the variable metadata that gatherer actually counts. The host
library lacks the debug `nir_validate_shader` symbol; no such validation is
claimed. Assertions in the extracted policy and fixture remain enabled.

Private accepted output: `.local/pc-c04-full-final`. Reproduce with
`check_full_wave_chooser.py --mesa-source <pin> --host-build <host build>
--native-build <generated native headers> --out <fresh directory>`.
The older partial fixture and its failed exploratory runs remain unchanged.

No policy override is justified by this finite corpus. Physical wave/WGP
performance, actual cooperative-matrix/ray-query support, GPU numeric behavior
and complete RADV pipeline qualification remain separate. This run loads only
a CPU fixture, never a Vulkan driver or GPU executable. No PS5, native execution,
application change, cache enablement, network or CI.
