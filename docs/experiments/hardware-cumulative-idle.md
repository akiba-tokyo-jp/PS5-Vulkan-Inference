# Cumulative shared-driver qualification and integration

Main integrates selectable, model-independent compiler and completion mechanisms.
The source-merge criterion is standalone driver benefit with no established
slowdown in other tested work. MOSS whole-image speed is not a prerequisite.
Client application/kernel changes belong to their own development work. Read
the [integration contract](../driver_integration_contract.md) before relinking.

## Composition and controlled difference

The first combined profile includes the shared completion-snapshot correctness
fix, H1 half selection before F32 widening and H3 conservative late LICM. This
new cumulative profile adds the previously measured cached idle-completion path.
Both controls retain the same correctness prerequisite. Unimplemented plans,
global wave overrides and visibility/cache weakening are not enabled.
The [integration ledger](hardware-integration-ledger.md) preserves earlier scope.

Only `winsys_ps5_radv_ps5_winsys.c.o` changes relative to the first H1/H3 generic
archive. All 704 member occurrences are compared; the shader/compiler is
unchanged. The generic composed archive SHA-256 is
`cc86b71a6eae92c1f2b54a1448d08db81293576f72c3e469b11ce9f510793f41`.

The exact control/candidate winsys donor sources pass actual-function host
idle/pending/concurrent-submit/wrap and completion-reconstruction checks: the
original reconstruction reproduces 5 false completions in 24 schedules; the
fixed donor has zero. Seven identical shader modules validate for Vulkan 1.1.
Client-native platform/allocator members are preserved by archive composition;
the prepared client-native archive is a host result, not a new MOSS execution.
See [build records](hardware-cumulative-build-results.json).

## Primary model-independent tests

Use five new independent alternating AB/BA launch pairs, 256 dispatches per
GPU timing batch, two warmups and five warm batches per matrix shape. Each
launch also covers completed-fence queries, copy, timeout, fragmentation and
two-thread concurrent submission. Only one identified native title is active;
every launch ends through normal OS close. No model or MOSS engine is linked.

All 68,894,800 matrix scalar readbacks and 10,485,760 additional half-encoding outputs pass.
All 14 captured shader binaries/resources match between arms, including both
half-encoding waves. The driver change affects CPU completion polling rather
than generated GPU arithmetic. Completed-fence queries are 10,000-call batches;
report their per-call equivalent without interpreting it as inference time.

| Metric | H1/H3 control | Cumulative candidate | Paired time change | 95% interval |
| --- | --- | --- | --- | --- |
| Completed-fence query equivalent, ns | 350.4344 | 31.6172 | -90.9753% | [-91.0295%, -90.9209%] |

All 24 matrix timing intervals support less than a 5% time increase, with
unchanged ISA/resources. All 42 generic metrics have zero established regression
above 5% under the declared paired-interval rule; six p95 intervals remain
inconclusive for non-inferiority. Do not relabel uncertainty as proven universal
non-regression. Intervals use Student t on five paired log ratios, df=4, without
multiple-comparison adjustment. Clocks, thermal state and long-term tails are
not controlled by that calculation. No timestamp falls outside its recorded
CPU envelope. See the [full matrix](hardware-cumulative-results.json) and
[generic driver](hardware-cumulative-generic-results.json) records.

The separate H1/H3 matrix gains and original controls remain in the
[compiler report](hardware-compiler-qualification.md). Their generic records
are also reviewed independently: [H1](hardware-fma-generic-results.json) and
[H3](hardware-licm-generic-results.json), 42 metrics each, zero established
regressions above 5%, with the unresolved tail intervals retained. Independent
percentages are never added to claim a cumulative speedup.

## LLM client regression

The unchanged tiny 15M Q4_0 model uses 64-token prefill, 32-token decode,
context 128, two warmups and five warm repeats, with complete logits and actual
GPU placement. It is a client regression, not the primary adoption gate.
All 7,392,000 GPU A/B scalars and greedy tokens match exactly.

| One-launch exploratory metric | H1/H3 control | Cumulative candidate |
| --- | --- | --- |
| Prefill tokens/s | 13148.879 | 13150.827 |
| Decode tokens/s | 1513.368 | 1521.590 |

The existing CPU-reference NRMSE remains 1.159915% against the unchanged 1% gate on both arms.
It stays failed. Exact driver-delta equality is separate from full-model
quality acceptance. One launch per arm does not qualify production throughput,
long KV contexts, other quantizations or every future LLM. See the
[LLM record](hardware-cumulative-llm-results.json).

This follow-on performs zero image-generation POSTs. Earlier H1/H3 MOSS results
are retained as compatibility context; MOSS application tuning is outside this
driver task. The original MOSS SELF is restored and admitted to return the
test console to its owner, rather than to establish an image-speed gate.

## Integrated source and build profiles

The useful shared mechanisms are merged as selectable source. No model-name or
MOSS-setting rule is added. `build_profile.py` exposes `control`, `mixed-fma`,
`late-licm`, `combined` and `cumulative-idle`; each is manually host-built.
Across those profiles, all 441 ELF executable sections match the corresponding tested donor instruction bytes.
This is an instruction-section comparison, not a whole-archive equivalence
claim; source-path/data/relocation/build identity remains in each manifest.
See [host build checks](hardware-profile-host-results.json) and the
[integration decision](hardware-source-integration-results.json).

Source integration is separate from default activation, universal tail proof,
full-model quality and production cache identity. Profiles require persistent
shader/pipeline caches to be disabled before backend initialization. New cache
identity, larger clients, all float modes, full CTS and new compiler lifetime
stability remain open. Earlier winsys-only 30-minute soaks are historical
evidence and do not qualify every combined compiler/client scenario. These
limits do not turn an unchanged MOSS time into a veto of a useful driver feature.

## Restoration and rollback

The exact original SELF is read back byte-for-byte; original 14 gates,
Turbo/upload cases, 16 fusion and 20 mask-15 readbacks pass. Native/gateway
owners match, both services are ready with zero jobs and no fault retention.
All 52 standalone normal-close receipts across the development series are
verified. The service is freshly restarted, weights unloaded and initial
health `gpu_verified=false`. The test console is released; source integration
does not replace its running application with a candidate. See the
[final restoration receipt](hardware-cumulative-restoration-results.json).

Keep the `control` profile and original client SELF/configuration for rollback.
On uncertain completion retain resources for ordinary title close. No force
termination, GPU reset, manual in-flight free, firmware/registration change,
proprietary SDK code, raw private prompts/logs/binaries, CI or GitHub Actions
is part of this integration.
