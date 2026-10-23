# Remaining 27 candidates: PC development follow-up

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`.
Integration branch: `pc-next/combined-followup`.
Mesa: `1ba9874f478657ccf6da72ce55f0260164cc0bd0` (26.2.0).

This follows the preserved [51-candidate report](driver-development-offline-coverage-20261023.md).
Its 27 candidates without a new runtime-source delta receive executable PC
implementations or bounded source fixtures here. Independent `pc-next/*`
branches preserve each verification control and each review correction.
The [machine-readable rollup](pc-remaining-work-20261023.json) retains previous
dispositions as historical records, alongside the new evidence. Candidate IDs
are coverage units, not a count of independent runtime optimizations.

**PC work complete; native execution prohibited.** All 27 IDs have executable
PC evidence and an explicit runtime disposition. The fresh 704-member control
rebuild, all four two-stage profiles, eight standalone compile/link/package
artifacts, archive/body checks and final manual utility suites passed. This
completion does not qualify PS5 execution, performance, alternative runtimes,
or a newly activated client driver.

## What changes and what remains a prototype

Production PC tooling changes cover output transactions, compiler/environment
provenance, real compiler-package closure, C/C++ driver pairing, long Windows
paths, per-unit dependency stabilization, full system-header dependency capture,
bounded corpus admission, and independent quality gates. These improve the
maintained build and verification tools; they do not imply faster GPU execution.

C09 supplies a separately selected, bounded ACO runtime-source candidate.
Existing production mechanisms are retained for candidates whose source checks
find no justified replacement. Lifetime, sparse rollback, visibility batching,
initialization coverage and dependency-elision designs remain executable CPU
prototypes when the native ownership/ABI proof is incomplete. Public backend
inspectors and reference models are not AGC/HIP/CUDA runtimes.

| ID | PC implementation and evidence | Runtime disposition / remaining gate |
|---|---|---|
| A01 | C/C++ compiler admission, long-path patch application, dependency stabilization, full SDK-header capture and full-archive preparation | Build tooling changed; no native execution or new release qualification |
| A02 | Atomic output failure/interruption/rename/race tests; corpus output containment | Production PC output handling corrected; no GPU runtime change |
| A03 | Compiler environment rejection, actual path/flag/header object matrix, wrapper/implementation/DLL/resource/config closure | Production provenance hardened; system DLLs and arbitrary dynamic plugins remain outside the package closure |
| A06 | Actual local Git exact apply, clean forward port, conflict and explicit resolution, with compiled semantic oracles | Maintained patch workflow implemented; a different actual Mesa pin still needs its own review/build |
| Q10 | Complete existing timeline install/GC/wait/destruction fixture, allocation failures and lock-drop schedules | Existing runtime retained; actual scheduler/native sync behavior unqualified |
| Q11 | Bounded queue/dependency/lifetime CPU model with immutable input ownership and fault retention | No independent hardware queue or asynchronous overlap backend implemented |
| M03 | Actual BO wait/tracing consumers plus primary/secondary/BDA attribution and conservative unknown-address fallback | Native universal last-use attribution not admitted without complete resource capture |
| M07 | Actual sparse bind failure prefixes, coalescing and transactional rollback/retention prototype | No native prior-map journal or guaranteed rollback contract; no unsafe production rollback added |
| T01 | Actual copy/fill/update route and packet-boundary source fixtures | Existing packet routing retained; actual engine throughput unmeasured |
| T02 | Actual flush source and conservative frozen visibility-batching prototype | No proved production multi-request publication boundary; required visibility retained |
| T03 | Actual zeroing classes and stream copy; exclusive-retired initialization coverage prototype | Existing narrow zero-avoidance class retained; broader clear elision not admitted |
| T04 | Actual barriers/cache actions/CP waits plus executable dependency proof model | Unsafe elisions rejected; no required synchronization removed |
| C03 | Actual ACO scheduling/RA/wait/encoding with pre/post mutable-memory graph oracle | Existing scheduler retained; no new downstream scheduling heuristic justified |
| C04 | Complete real subgroup chooser/NIR usage and compiler/optimization/TU/aliasing matrix | Earlier fixture aliasing attribution corrected; no unjustified global build flag or wave override |
| C05 | Actual NIR vectorization across memory modes, with strict backing/page-end access bounds | Existing pass retained; native memory transactions and throughput remain unqualified |
| C06 | Actual dynamic signed/unsigned Q4/Q8 NIR-to-ACO compilation and independent decode/FP32 reference | No unverified dot instruction or production GGML-format compatibility claimed |
| C07 | Actual divergence/SMEM selection with aliasing-store and barrier counterexamples | Existing conservative uniformity policy retained |
| C08 | Actual subgroup lowering and defined-value checks for full/partial waves | Undefined source lanes excluded; no new wave-size policy |
| C09 | Bounded single-block integer entry-input recomputation, graph oracle and ACO resource comparison | Explicit opt-in candidate only; broader regressing policy rejected; native performance pending |
| C12 | Exact instruction/operand assembly/disassembly matrix, independent F16/integer-dot CPU references and future fixture data | Host encoding is not PS5 ISA support; capabilities remain unchanged |
| V03 | Actual Vulkan corpus runner linked to explicit CPU service stubs, failure/ownership cases, CPU references and validated shaders | Host Vulkan 1.2 instance admission returned -9; no GPU arithmetic or timing measured |
| X01 | Public standalone backend admission validator and dependency reference | No usable standalone public shader/dispatch/completion ABI implemented; synthetic admission cannot enable execution |
| X02 | Bounded ELF64/AMDGPU structural inspector and runtime admission gates | No HIP/HSA/KFD loader/runtime or qualified target ABI |
| X03 | Narrow owned elementwise source-to-GLSL prototype, actual host/IR arithmetic checks and validated SPIR-V | No CUDA runtime/binary compatibility; unsupported source semantics reject |
| X04 | Owned CPU I/O/completion model and actual bounded zlib decode | No SSD/DMA/hardware-decompression backend; cost inputs are explicit assumptions |
| X05 | Model-independent corpus, driver-selector and independent CPU quality contracts, stable scaled NRMSE | Shared test contract implemented; application graph/KV/residency policy stays client-owned |
| X06 | Bounded owned partition messages, exact CPU worker reference, failure latch and assumed-cost model | No network transport/distributed GPU memory or measured scaling |

## Evidence and reproduction

The lane ledgers list every independent branch, exact control and commit,
checker/input hashes, manual commands, successful results, rejected alternatives,
and the remaining native/contract gate:

- [Memory, timeline and transfer ledger](pc-memory-transfer-coverage.md) /
  [JSON](pc-memory-transfer-coverage.json): seven candidates, actual extracted C
  in optimized and fail-fast UBSan modes, and separate executable policy models.
- [Platform/backend/corpus ledger](pc-next-platform-offline-coverage-20261023.md) /
  [JSON](pc-next-platform-offline-coverage-20261023.json): eleven candidates and
  twenty verification units, including mandatory review corrections.
- Compiler lane evidence is linked from the final machine-readable rollup.
- [A03 direct identity-checker correction](pc-next-a03-identity-checker-environment.md)
  adds the shared environment gate, three normal/optimized tests and a fresh
  five-case actual compile/link/CPU matrix after the platform lane's control.
- [A01 full SDK-header correction](pc-a01-system-header-dependencies.md) adds five
  normal/optimized checks and real Clang evidence that `-MMD` omits a synthetic
  SDK header while normalized `-MD` includes it and detects its changed contents.
- [Compiler follow-up ledger](pc-next-compiler-followup-20261023.md) /
  [JSON](pc-next-compiler-followup-20261023.json) records all eight compiler
  candidates, the mandatory C09 constraint correction, and the actual public
  NIR-to-ACO entry-point check.
- [Archive layout guard](pc-a01-archive-member-order.md) and
  [objects-only shards](pc-a01-object-shards.md) preserve ordered duplicate
  occurrences and verify every compiled replacement body.
- [Standalone artifact preparation](pc-next-v03-abi3-standalone-link.md) binds
  the explicitly selected profile and ABI 3 adapter before local linking and
  packaging. Its [public SDK finite correction](pc-next-v03-corpus-sdk-finite.md)
  preserves strict warnings and the original corpus, with 603,648 independently
  checked values in each CPU mode. These tools never execute the target ELF/SELF.

Selected completed counts include 10,000 timeline cycles with zero fixture
leaks; 2,560,000 alias/release comparisons in the attribution model; 48,000
partial sparse rollback cases in its model; 33,792 actual copy-route cases;
65,664 actual visibility ranges; 432 actual zeroing classes; and 10,000 actual
barrier cases. These scopes overlap and are not independent GPU tests.

C04's 16 compiler/optimization/TU/aliasing combinations pass 39,936 chooser
cases. C05 includes 945 strict no-padding tails within 2,835 bounded shapes.
C06 compares 110,592 dynamic decoded values; C08 checks 25,514 defined lane
values. C12 issues 192 exact requests: the two AMDGPU-capable entry points each
accept/disassemble 41 of 64 forms; the other compiler lacks an AMDGPU target
and rejects all 64 for that toolchain reason. Independent CPU checks cover all
65,536 F16 encodings and 524,288 packed integer-dot cases. No new GPU instruction
is enabled by these results.

The corpus prepares 13 independent CPU cases and compiles/validates five GLSL
shaders. Its real runner executes twenty process cases per Python mode against
explicit CPU Vulkan stubs. Those stubs copy a deliberately labeled single word;
they do not execute the prepared shaders. CPU arithmetic, encoding, target-object
cross-compilation and PS5 execution remain separate evidence classes.

C09's mandatory corrected candidate preserves operand constraints and excludes
fixed, precolored and vector-aligned consumers. Its 288 synthetic ACO arms per
CPU mode include 72 constrained arms that remain unchanged. Six pressure cases
reduce spills and encoded size with no growth in that finite cohort. Separately,
52 public NIR inputs across three variants invoke the actual ACO public entry
156 times: all 52 code/resource pairs remain identical, with zero spills or
scratch. Their pressure stays below the transform threshold, so this check
establishes integration and non-regression for those inputs, not an optimization
gain. The superseded initial C09 patch is not admissible by itself.

The initial sequential complete-archive attempt and two later profile attempts
were interrupted by host filesystem exhaustion. The
[interruption record](pc-a01-interrupted-full-build.md) preserves the observed
562 object files and raw failing-log identity; it is not a completed rebuild.
Only identified closed, reconstructible generated aggregates were removed to
recover capacity. Compiled objects, source inputs, logs and rollback artifacts
were retained. A complete result requires a new compile of all 704 occurrences,
rather than reuse of that interrupted attempt.

## Corrections found during independent review

Initial passing cohorts remain in their original records. Admission requires
the listed follow-up branches, rather than just the initial candidate branch:

- T03 acquires an exclusive completed allocation before any modeled write.
- C04 retains the failed fixture history but withdraws an unreproduced causal
  claim about strict aliasing; the finite real compiler matrix passes.
- C05 checks all pre/post memory access extents, including strict page-end tails.
- X05 uses scaled norms/exponent ratios so tiny squared errors cannot underflow
  into a false quality pass, and overflowing finite differences remain failures.
- Q11 owns an immutable input inventory throughout execution and cleanup.
- X06 validates bounded exact primitives and takes an owned snapshot before
  hashing/serialization, with a latched malformed-input failure.
- V03 validates every portable ID/shader component and resolved containment
  before compiler/data/output work and again before source use.
- A01 always requests complete system-header dependencies; A03 enforces its
  environment policy in the directly invoked identity checker itself.

The machine-readable ledgers retain each mandatory follow-up relationship.
Failed broader C09 cost policies, unavailable tools and earlier incomplete
fixture attempts remain recorded; none is converted into a successful result.

## Completed integrated PC checks

The clean source for the fresh control archive and latter two profiles was
`f8a8c2a8fd76b9879052812320141f6573d36b39` and passed 232
manual utility tests in each mode without skips. The final PC-tooling source
`d24991a1113353ae67a83878461a41d04f9c3859` passed **248 tests normally and 248 under `python -O`**,
without skips. The nine real Windows-junction fixtures require host junction
creation capability and were actually executed in both modes. Their
[logical-directory correction](pc-a03-logical-build-directory.md) also admitted
all 704 original output records and 2,292 existing dependencies without modifying
the original database, dependency report or Mesa checkout.

The [fresh complete archive](pc-a01-full-archive-results.md) rebuilt all 704
occurrences with 704 actual compiler invocations
across four fresh shards. Each final body matches its compiled object; order and
duplicate occurrences are preserved. Earlier incomplete-attempt objects were not reused.
The archive SHA256 is `57f8926bd2c1181b93933609ac40622a126f53de1c5abbf9104601ee1af62848`.

All four fresh shards completed before an aggregate index failure exposed an
archive member-name alignment defect. The independent
[writer correction](pc-a01-archive-body-alignment.md), at source
`44db53271607d6a2cee6b4334eff219ba3499f1b`, was PC-tested separately. All
completed shard objects and input proofs were revalidated for successful
reassembly; no compiler was rerun during that reassembly. Compilation-source
identity and assembly-tool identity remain separate in the report.

Four explicitly selected development profiles passed both preparation stages,
for eight completed profile archives. Three recipes remain the historical
controls; the fourth explicitly adds corrected C09 recomputation. The first
two were built at `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3`, and the latter two
at `f8a8c2a8fd76b9879052812320141f6573d36b39`. Exact stage source/input/archive identities and every selected-body
proof are in the JSON rollup. Each has 704 ordered occurrences; unaffected
bodies remain byte-identical to the pristine reference. ABI 3 generic-adapter,
strong-symbol/source/object and semantic cache-identity gates passed. Persistent
caches remain disabled.

The [complete standalone artifact proof](pc-next-v03-complete-link-proof-20261023.md)
covers **four profiles times two fixtures = eight completed local links**:
the existing minimal fixture and the model-independent corpus. Host tools
compiled, linked, packaged and statically inspected the target artifacts;
artifact bodies and stage inventories were rehashed afterward. None of the
ELF/SELF artifacts was executed. This is not an application relink, a native
numerical/performance result, or complete Vulkan conformance.

The [first two profile archive proof](pc-a01-completed-profile-archive-proof.md),
[last two profile archive proof](pc-a01-remaining-profile-archive-proof.md)
and [first four artifact proof](pc-next-v03-first-profiles-link-proof-20261023.md)
remain separate historical cohorts. Capacity failures, the canceled preparation
before independent-review corrections, and the rejected precompile logical-path
attempt remain identified. Later passing runs do not overwrite those failures.

## Native boundary, adoption and rollback

There were zero PS5 connections, health queries, title/service operations,
deployments or native tests in this task. No MOSS/LLM application was changed,
relinked or activated. No GPU instruction capability, precision contract or
persistent shader/pipeline cache was enabled. No CI or workflow was started.
Historical failed LLM CPU-reference quality and unresolved tail intervals remain
unchanged. This task assigns no achieved PS5 speedup or whole-inference estimate.

Keep the three existing development recipes as explicit controls. The new C09
recipe is separately selected and remains unqualified for native use. Roll back
a verification unit to its declared parent/control, or select an unchanged
recipe; CPU prototypes have no runtime switch to undo. A future application
adapter/relink must meet the shared ABI/provenance contract and preserve its
original artifact. Actual native numerical, ownership, performance and lifetime
gates require a separately authorized task. Public ABI gaps are not waived by
passing PC models. This branch is not a new native-qualified release.
