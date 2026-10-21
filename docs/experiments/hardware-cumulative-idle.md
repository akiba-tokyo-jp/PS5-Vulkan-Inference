# Cumulative H1/H3 and idle-completion experiment

The owner requested a follow-on cumulative candidate after the H1/H3 combined
series. Branch: `experiment/hw-cumulative-idle`. Preserve that completed series
and compare the H1/H3 driver with the same driver plus the earlier measured
idle-completion speed path. The shared completion-snapshot correctness fix
remains enabled on both arms. This experiment is not adopted by its existence.

Only `winsys_ps5_radv_ps5_winsys.c.o` changes relative to H1/H3. Reuse the exact
previously qualified control/candidate winsys objects at the same Mesa pin.
`driver/mesa/compose_cumulative.py` verifies both donor archives, patch identities,
the client's control object and all 704 member occurrences before composing a
fresh archive. Shader/compiler, client allocator/platform members, caches,
precision, models, application objects and settings remain unchanged.

The earlier speed option returned already-observed completion for an idle
submitted snapshot. It had a faster hot completed-fence query, but no practical
MOSS improvement and unresolved quality/tail acceptance. Keep that evidence
separate from this new interaction test; adding independent percentages is
invalid. See the [integration ledger](hardware-integration-ledger.md) and
[earlier completion report](submit-wait-qualification.md).

Start with five new independent alternating AB/BA minimal launch pairs, 256
dispatches per GPU batch, complete matrix/half-encoding references, query/fence,
copy, timeout, fragmentation and bounded concurrent stress checks. Retain
per-launch dispatch/fence median and tail results. The new compiler's existing
host NIR checks remain applicable; rerun actual winsys idle/pending/concurrent/
wrap and completion-reconstruction host checks on the reused donor source.

Then compare the unchanged small LLM against a fresh H1/H3 control as a client
regression, retaining full logits, tokens, placement and memory checks. Preserve
the known failed 1% small-LLM CPU-reference gate; exact driver-delta equality is
a separate result. MOSS is an optional compatibility/startup-admission check,
not the optimization target or a mandatory timed-generation/adoption gate.
No new MOSS kernel/application optimization is included. Check scratch storage
capacity separately from GPU memory and archive only verified normally closed
outputs when necessary.

Assess Compute, LLM and image generation as separate clients with equal standing.
An unchanged MOSS time is not a veto if a representative Compute or LLM case
has a reproducible useful improvement and other tested clients do not regress.
Use at least a 5% reduction for the declared low-level target mechanism, or a
3% practical application reduction, with independent repetitions and supported
timing uncertainty before claiming the corresponding benefit. The first
application pair is an exploratory screen; an interesting result needs new
independent application pairs. Do not infer whole-model acceleration from a
completed-fence hot loop.

The owner's adoption rule is useful standalone driver improvement with no
established slowdown elsewhere. Qualify general Vulkan compute, copy, dispatch,
completion/synchronization and resource behavior; model-specific whole-inference
speed is not a prerequisite for merging a useful shared-driver change. Add no
model-name or MOSS-setting dispatch rules.

Source integration and default runtime activation are separate decisions. Merge
a numerically qualified useful transform with supported non-regression evidence
as a selectable driver feature, without claiming full-model acceptance. Record
which mechanism/client is qualified. Default activation additionally requires the relevant quality,
capacity, tail and new bounded stability gates, including no unexplained p95
regression above 5%. Retain the existing CPU-reference failure honestly; exact
GPU A/B equality does not turn it into a quality pass. An inconclusive or
regressing candidate remains an isolated experiment. No image-only adoption
rule is imposed on this shared inference driver.

Use one identified native GPU title and one-use owner permits. On uncertain
completion retain resources until ordinary OS close; never force-kill/reset or
manually release in-flight storage. Restore the exact original MOSS and validate
its numerical gates, owners and ready/idle services afterward. No CI or GitHub
Actions is permitted. Results are pending, not claimed by this preparation.
