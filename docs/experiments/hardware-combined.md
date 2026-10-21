# Combined half-select and late invariant addressing experiment

The owner requested a separate combined driver after individual H1/H3 tests.
Branch: `experiment/hw-combined`. Individual candidates and their measured
controls remain intact. This branch composes the same native compute-only
transforms, first half selection before F32 widening, then conservative late
LICM, with both experimental defines enabled. It retains F32 accumulation,
floating-point controls, PS5 instruction restrictions, barriers and queue policy.
The default driver remains unchanged.

MOSS's lack of an individual whole-image gain does not invalidate a compiler
pattern for every LLM. Model dimensions, quantization, shader specialization
and backend versions can exercise different patterns. Keep the individual and
combined variants available as opt-in experiments; accept performance/quality
for a specified client and fixture, not by extrapolating from one small model.
Do not add the individual percentages to predict the combination.

Qualification starts with a new common-control versus combined minimal
series. Both use 256 dispatches per timed batch, preserving the shader and input
generator and extending the timing interval relative to the earlier 16-dispatch
series. Use five independent alternating launch pairs, two warmups and five
warm batches, full matrix/half-encoding readbacks, captured ISA/resources and
ordinary title closure. Keep batch sizes and source/archive identities explicit;
do not pool the two timing series.

Then run the unchanged small LLM and a fresh same-condition MOSS control versus
combined driver. Preserve exact application objects and native allocator/
physical-device/platform members; replace only `radv_shader.c.o`. MOSS retains
1024x1024, four Euler steps, CFG 1, seed 20261020, identical conditioning/LoRA,
F16 storage/F32 accumulation and the original service contract. Compare both
with the existing 44.839066-second observation, using the fresh control to
isolate the driver factor. Full output, precision, memory, quality and timing
gates remain separate. The known small-LLM CPU-reference NRMSE failure is not
relaxed or a reason to delete potentially useful compiler options.

Persistent caches remain disabled; a cache-enabled release needs a distinct
verified build/cache identity. Restore the original SELF/settings and verify
its numerical gates, actual owners and ready/idle services afterward. Production
adoption requires the remaining client/quality/tail gates. No CI or GitHub
Actions is allowed. Results will be recorded in the shared qualification report;
this preparation document claims no combined speedup.
