# Current downstream status

This page describes PS5 Vulkan Inference, the derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The imported
upstream active page is [historical context](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/docs/VULKAN_PROBE_ACTIVE.md),
not this fork's task queue.

## Completed bounded current-profile revalidation

The [current-profile report](experiments/current-driver-revalidation.md) and
[selected measurements](experiments/current-driver-revalidation-results.json)
record completed short functional and fixed statistical cohorts. The original
SELF has been restored in full, startup numerical admission passes, and the
native/gateway services are ready and idle. A fresh lazy model-load state is
recorded explicitly in the report. No new MOSS generation or CI was requested.

Both 30-minute continuous-submission soaks passed. The separate repeated-lifetime
case remains unqualified after an owner-reported power-off of undetermined
cause; two later 60-second lifecycle cases passed without replacing that gate.
The unchanged temporary compatibility runtime was restored once with explicit
owner authorization, followed by fresh boot/service guards and restoration of
the project's existing title mapping. No firmware or registration changed.

All six expanded LLM pairs have exact GPU A/B equality across 46,656,000 values.
Only the short Q8 case meets the CPU-reference gate; the other five fail equally
on both driver profiles. Explicit float-control comparisons pass within their
bounded modes and vectors. Same-profile cache reuse passes, but shared compiler
profile UUIDs fail the cache-release gate and production caches remain disabled.

The 15 cumulative-versus-combined pairs reduce completed-fence query equivalent
medians from 350.306 ns to 31.585 ns, a paired 90.953% time reduction. In the
42-metric simultaneous family, 35 metrics qualify within a 5% time-increase
boundary, seven remain inconclusive, and no regression above 5% is established.
Four of six prior focused tails qualify. This is a query microbenchmark, not a
whole-inference speed claim. The completed individual-profile/matrix cohorts
and their exact statistical outcomes are in
[the performance record](experiments/current-driver-revalidation-performance.json).
An initial missing-diagnostic H1 failure is retained separately from the
replacement fixed cohort. Source integration and default activation remain
separate from these bounded qualification results.

## Shared completion work

The correctness branch rechecks the submitted sequence around marker sampling.
The qualification branch adds an optional cached-completion return for an idle
queue. Both use the same correctness fix and pinned Mesa source.

Five independent standalone A/B pairs and two 30-minute soaks completed. Integer,
copy, and reference GEMM readbacks passed. MOSS's 12 images were identical and
warm pool use remained constant. Its candidate median, 44.839260 seconds, is
effectively unchanged from the existing 44.839066-second measurement.

The small LLM's complete GPU A/B logits match. Its CPU-reference NRMSE is
1.159915%, failing the predeclared 1% limit identically on both arms. A p95
outlier also prevents a strict tail non-regression claim. The idle fast path
is default off and unadopted. See the [full qualification report](experiments/submit-wait-qualification.md).

## Restoration before the current revalidation

Before the current follow-on, the original MOSS SELF was restored and read back
byte-for-byte. Its startup
numerical admission passed; native and gateway services were ready with zero
queued/running jobs and no fault retention. The process was freshly restarted,
with model weights not loaded and health `gpu_verified=false` in that initial
state. First generation will reload weights.

## Shared compiler development

H1 selects packed-half values before redundant F32 conversions, allowing the
existing supported mixed FMA. H3's compiler arm revisits late invariant
addressing using conservative Mesa LICM. Each independent candidate completed
five alternating native launch pairs with exact matrix results and no observed
resource growth. Added half-encoding diagnostics also passed. Both require
explicit profile selection. Their shared source is integrated on main. The small
LLM's exact driver delta passes, while its unchanged
CPU-reference NRMSE gate still fails. Full MOSS results and restoration are in
the [compiler qualification report](experiments/hardware-compiler-qualification.md).

Wave32/64 performance reverses by matrix shape, so no global wave override is
selected. Required cache/barrier/queue behavior remains intact. Persistent-cache
acceleration is deferred under the existing MOSS disable policy; experimental
compiler tests isolate caches before initialization. No CI or GitHub Actions
was started. Main carries the integrated selectable source and selected
evidence; the linked `experiment/hw-*` branches retain independent comparisons.

The owner-requested combined H1+H3 driver has its own longer-batch five-pair
minimal series and fresh MOSS/LLM controls, recorded in the compiler report.
Individual and combined options are retained for future client qualification;
a small model or absent MOSS gain cannot characterize every LLM. The final
original-service restoration includes this additional series.

## Shared-driver integration decision

Standalone driver improvement and non-regression are the merge criteria. The
cumulative profile combines H1/H3 with cached idle completion; its own generic
suite measures compute, copy, dispatch, fences, timeouts, fragmentation and
concurrent submission before the LLM client regression. MOSS application tuning
belongs to its own development work and is not a driver adoption gate.
See the [current cumulative report](experiments/hardware-cumulative-idle.md)
and [client contract](driver_integration_contract.md). Source integration does
not silently enable every profile or claim all tail/client gates passed.

## Downstream LLM client observations (2026-12-12 .. 2026-12-14)

The standalone `PS5-Qwen-Flash-Next` OpenAI-compatible HTTP/SSE server (Title
`PPSA99191`, `qwen3.8-flash-next`, `n_ctx = 2048`) initially linked qualified
revision `872cc1264ad8ba5d6b888b092968fa5858a38c58` (`cumulative-idle` profile,
persistent shader/pipeline caches disabled) and maintains **17/17** exact greedy
token parity across its 17-request single-turn, 2-session multi-turn, and
761-token long-prefill recovery suite (`122,706.39 ms` suite total after
application-layer KV/alloc/idle optimizations). Two earlier isolated driver
rebuilds — PS5 winsys 32-pause spin polling + 50..200 us adaptive backoff +
batch sync scan + 2 MiB CS chunk reuse (`150,884.5 -> 151,349.0 ms`, `+464.6 ms`)
and Mesa NIR vector half-select + ACO bounded two-use recompute (`150,884.5 ->
150,860.6 ms`, `-23.8 ms`) — preserved **17/17** parity but remained within
measurement noise and were not adopted.

On 2026-12-13, two scoped RADV queue/winsys completion and preamble refinements
were validated back-to-back on the live PS5 17-request suite against the
`122,706.39 ms` (`cumulative-idle`) control:
1. `D1` (light `BOTTOM_OF_PIPE_TS` completion `GCR=0x000` on unobserved submits /
   `GCR=0x200` `GL2_WB` on signaled submits + non-waiting preamble `INV_ICACHE`
   elision + gated `RADV_PS5_SUBMIT_STATS`): `122,706.39 -> 122,367.63 ms`
   (`-338.76 ms`, **17/17** exact greedy parity).
2. `D1B` (`cumulative-gl2-mid-split`, adding an ABI-preserving per-queue
   `mid_chain_preamble_cs` that emits `INV_SCACHE | INV_VCACHE` without `INV_L2`
   on non-waiting submits immediately following an unobserved mid-chain submit):
   `122,706.39 -> 122,247.01 ms` (`-459.38 ms`, **17/17** exact greedy parity;
   `R2_exact_short` `21.805 -> 22.250 tok/s`, `R4_long_exact` `21.841 ->
   22.169 tok/s`). Integrated as selectable profile `cumulative-gl2-mid-split`.

Three further RDNA2/RADV compute-barrier and dispatch experiments were then
validated back-to-back on top of `cumulative-gl2-mid-split`:
3. `D3A` (`cmd_buffer->qf == RADV_QUEUE_COMPUTE` buffer-barrier `GL2` retention):
   `122,247.01 -> 122,304.95 ms` (`+57.94 ms`, **17/17** parity). Diagnostic
   finding: because PS5 sets `num_compute_queues_on_gfx = 4` with
   `ip[AMD_IP_COMPUTE].num_queues == 0`, RADV maps the non-graphics
   `VK_QUEUE_COMPUTE_BIT | VK_QUEUE_TRANSFER_BIT` queue family (`queue_family_index == 1`)
   onto `cmd_buffer->qf = RADV_QUEUE_GENERAL`. Every general `VkMemoryBarrier`
   (`image == NULL`) therefore failed `cmd_buffer->qf == RADV_QUEUE_COMPUTE` and
   emitted 16-RB `FLUSH_AND_INV_CB_META` + `FLUSH_AND_INV_DB_META`, full EOP
   `CACHE_FLUSH_AND_INV_TS_EVENT` DRAM `RELEASE_MEM` + `WAIT_REG_MEM` polling,
   `PS_PARTIAL_FLUSH`, and `GL2_WB | GL2_INV` 4 MiB L2 invalidations between
   every pair of compute dispatches (~2,000 barriers/token).
4. `D3B2` (`cumulative-compute-gl2`, introducing
   `radv_cmd_buffer_is_non_graphics_compute()` to elide unreachable CB/DB/EOP
   flushes and retain shared `GL2` across GPU-internal buffer barriers on
   non-graphics compute queues while honoring `HOST_WRITE` `INV_L2`, `HOST_READ`
   `WB_L2`, and non-MEC `<4 KiB` `PKT3_WRITE_DATA` `MEM_GRBM` fencing):
   **`122,247.01 -> 119,476.77 ms`** (`-2,770.24 ms` vs `D1B`, **`-3,229.62 ms`**
   vs `cumulative-idle`, **17/17** rows faster, **17/17** exact greedy parity;
   `R2_exact_short` `21.805 -> 24.420 tok/s` `+12.0%`, `R4_long_exact` `21.841 ->
   24.680 tok/s` `+13.0%`, Cohort A mean `16.462 -> 17.354 tok/s`, Cohort B mean
   `14.794 -> 15.188 tok/s`, 761-tok `LP2` prefill `29,609.39 -> 29,460.29 ms`
   `25.83 tok/s`). Integrated as selectable profile `cumulative-compute-gl2`.
5. `D3C` (command-buffer deduplication of repeated compute shader `CP_DMA` L2
   prefetches on top of `D3B2`): `119,476.77 -> 119,668.38 ms` (`+191.61 ms`,
   **17/17** parity) — excluded because async `DST_NOWHERE` `CP_DMA` prefetches
   helpfully re-warm shader ISA lines evicted from the 4 MiB `GL2` by large
   matrix-vector weight reads.
6. `D2` (`0001-ps5-isolate-persistent-cache-by-profile-id.patch`, integrated on
   top of `cumulative-compute-gl2` as `cumulative-compute-gl2-cache`): derives a
   Blake3-scoped `disk_cache` `driver_id` and `VkPipelineCache` header UUID from
   `RADV_PS5_PROFILE_CACHE_ID` while keeping persistent caches disabled whenever
   no profile ID is provided. Qualified standalone on `PS5-Qwen-Flash-Next`
   across a 5-boot + 2x17-request lifecycle protocol: disabled control created
   `0` instances / `0` files; alternate profile ID produced a distinct 32-hex
   `scoped_driver_id` (`8cb45517005014eb258beaa17ea99fd5` vs
   `f520f163562b430a8b7ccbd460fad1f1`) with `0` cross-profile hits; and warm
   process restart after populating all 79 lazily compiled `ggml-vulkan`
   pipelines achieved **`157/157` (100%) cache hits (`misses = 0, puts_queued = 0`)**,
   **17/17** exact greedy parity, **`R0_cold` prefill/TTFT `4,989.2 -> 4,180.8 ms`
   (`-808.4 ms` / `-16.2%`)**, **`R0_cold` decode `11.264 -> 12.109 tok/s`
   (`+7.5%`)**, and **17-request suite total `122,706.39 -> 121,623.09 ms`
   (`-1,083.30 ms`)**.

Combined in production on `PS5-Qwen-Flash-Next` (`main` baseline
`c2_c6_wave64_router_qsa_pairs_primary_preadv`, pinning `PS5-Vulkan-Inference`
`d03eaf7e66a2595517e17b1b7bbc02823625d8b0` / `cumulative-compute-gl2-cache` with
Blake3 `RADV_PS5_PROFILE_CACHE_ID` isolation), warm restarts achieved **139/139
(100%)** persistent pipeline-cache hits (`misses = 0`) and **17/17** exact
greedy parity across the 17-request HTTP/SSE suite (`80,611.8 ms` with warm
12-slot NVMe SSD prefix cache; `109,685.2 ms` cold SSD prefix, subsequently
reduced to `108,722.05 ms` via in-place recurrent-state and zero-copy decode
graph views).

On 2026-12-14, three architectural driver and driver-engine coordination
mechanisms were evaluated on live PS5 against the `108,722.05 ms` cold-SSD-prefix
baseline:
7. `A1` (hardware PM4 `PKT3_COND_EXEC` 48-layer zero-split GPU speculative MoE
   chaining across `radv_ps5_cs.c` / `radv_cmd_buffer.c` and Wave64 `topk_moe_f32`):
   `108,722.05 -> 128,322.06 ms` (`+19,600.01 ms / +18.03%`, **17/17** exact
   greedy parity) — **excluded** because top-10 sparse MoE routing at 15.1%
   expert residency incurs `~12.0` miss bailouts/token (`6,667` bailouts across
   `557` decode tokens, re-recording ~6x more layers on CPU) and mandatory
   per-layer `CS_PARTIAL_FLUSH + WB_L2 + PFP_SYNC_ME` barriers serialize CP PFP
   command prefetch behind ME shader completion even on 0-miss tokens.
8. `A2` (`0001-ps5-pace-fence-wait-spin-and-micro-sleep.patch`, integrated as
   selectable profile `cumulative-compute-gl2-cache-fastwait`, paired with
   client-native `1.0 ms` unlocked atomic kick-thread spin-polling and
   startup-prewarmed `8,192`-set dual-partition persistent `VkDescriptorSet`
   reuse across 49 intra-pass splits): `108,722.05 -> 108,674.70 ms` (`-47.35 ms`,
   **17/17** exact greedy parity), consistently accelerating decode across all
   three cohorts (Cohort A `21.537 -> 21.701 tok/s`, warm-exact `26.845 ->
   27.105 tok/s`, `R2_exact_short` `32.445 -> 32.741 tok/s`, `R4_long_exact`
   `31.573 -> 31.944 tok/s`, `LP4_recovery_2` `19.268 -> 19.461 tok/s`).
9. `A2 + A3` (combining `cumulative-compute-gl2-cache-fastwait` + persistent
   descriptors + adaptive kick spin-polling with 3,968-slot Direct-RAM MoE pool
   expansion `+384 MiB` / `3,731`-slot startup prewarm): **`108,722.05 ->
   104,950.21 ms`** (`-3,771.84 ms / -3.47%` cold-SSD-prefix, **17/17** exact
   greedy parity; 0-miss warm `R4_long_exact` **`36.731 tok/s`**, `R2_exact_short`
   **`33.077–33.227 tok/s`**, Cohort A mean `22.000 tok/s` cold / `22.702 tok/s`
   warm, Cohort B multi-turn decode `17.677 -> 18.477–18.680 tok/s`, 761-token
   `LP2` prefill `28,208.41 -> 27,308.35 ms` / `27.87 tok/s`).

## Remaining qualifications

Full CTS for these artifacts, larger production LLMs, model/context coverage
beyond the fixed six cases, other console revisions/firmware, multi-console
execution, and long lifetime stability are unproved.
Other catalog branches remain plans unless their own implementation/evidence
says otherwise. Future work requires its own scoped experiment and acceptance.
