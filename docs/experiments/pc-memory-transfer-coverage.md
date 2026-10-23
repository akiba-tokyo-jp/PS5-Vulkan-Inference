# PC follow-up coverage: Q10, M03, M07 and T01-T04

All seven assigned PC follow-ups now contain executable verification and, where
applicable, implemented policy prototypes. This is not another source-only
disposition. Each independent `pc-next/<id>-*` branch has its own commit, report,
selected exact results and an explicit common control. The
[seven-ID ledger](pc-memory-transfer-coverage.json) is the integration reference.

Runtime control is `197d11e11c34ccb47d018455af71cdabd6c7c57f`, with the pinned
Mesa tree and immutable vector/H3 overlay admitted by recorded hashes. Branches
stack the shared PC runner/tooling only; they do not change runtime patches.
T03's required follow-up admits retirement before the first write. Do not omit
that follow-up when selecting its earlier experiment commit.

| ID | Implemented PC work and actual source checks | Runtime outcome |
| --- | --- | --- |
| [Q10](pc-q10-timeline-lifecycle.md) | Actual full timeline control through wait: 18 lifecycle/failure cases, 10,000 pending/install/GC cycles and two deterministic lock-drop interleavings | Existing timeline retained; no replacement justified |
| [M03](pc-m03-last-use-attribution.md) | Actual trace-reader/wait/add-buffer consumer; bounded primary/secondary/BDA prototype: 80,000 submissions and 2,560,000 alias-release comparisons | Unknown/incomplete capture falls back globally; production tracker not admitted |
| [M07](pc-m07-sparse-transactions.md) | Actual buffer/opaque bind functions and C coalescer; 10,000 map cohorts, 48,000 partial rollbacks and 3,120 rollback-failure retention cases | Candidate waits for production prior-map journal and public mapping contract |
| [T01](pc-t01-route-packet-boundaries.md) | Sixteen actual route/packet/gate functions; 33,792 copy routes, 14,430 decoded DMA packets and 32 family gates | Thresholds retained; PC cannot establish target crossover |
| [T02](pc-t02-visibility-batching.md) | Actual flush loop: 65,664 ranges; frozen-publication C candidate: 10,000 actual-source comparisons, preserving every fence | No matching multi-request production publication callsite; no poll/alias batching |
| [T03](pc-t03-initialization-coverage.md) | Actual constructor/stream functions: 432 zero classes, four failures and 420,000 copied words; byte-coverage/error policy prototype | Existing Q06 private-command policy retained; zero additional required clears removable |
| [T04](pc-t04-dependency-packet-proof.md) | Actual barrier/cache/stage control and CP/completion packets: 10,000 cache + 10,000 barrier cohorts; dependency/alias/image/part oracle | Existing bitmask/busy-state merging already covers proven duplicate cases |

Every successful C fixture passes optimized and fail-fast UBSan builds. The five
Python policy models also pass normally and under `python -O`. Model/fixture
categories overlap; counts are per successful mode and must not be summed into
an inflated independent-case total. A generic/dGPU/SDMA control in a CPU fixture
does not advertise a new PS5 feature. Real pending GC and barrier control are
executed, while mutex/binary-sync, access-flush classification, mapping, image
metadata and physical visibility remain explicitly modeled service boundaries.

No new runtime patch was admitted. The tested prototypes feed actual-source
comparators or consumers and supply concrete rejection/counterexample evidence:
incomplete BDA use can free too early; failed sparse rollback must retain owners;
poll dedup can miss a GPU write; completion is not clean bytes; identical barrier
bits after intervening accesses still need an ordering action. The only proven
zero-avoidance class and local barrier merging already exist in production.
Installing unused helpers or weakening those contracts would not satisfy the
requested shared-driver improvement. This does not rule out a future LLM or
other client with a distinct, explicit opportunity.

Adopt the maintained PC fixtures and reproducible prototypes as validation
assets. Reopen a runtime candidate when its ledger admission condition is met.
No PS5 target runtime crossbuild was needed because no runtime unit changed;
all executables produced here are host fixtures. No console connection, health
query, GPU operation, driver loading, application change, deployment, network,
push or CI occurred. Persistent caches remain disabled. No native speedup or
new native qualification is claimed. Existing quality/tail failures remain
unchanged. [Upstream provenance and notices](../../UPSTREAM.md) are preserved.
