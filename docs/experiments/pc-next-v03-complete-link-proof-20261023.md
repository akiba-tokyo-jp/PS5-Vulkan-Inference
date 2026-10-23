# V03: all eight local artifacts linked and statically postvalidated

All four explicit driver profiles completed both the original minimal fixture and the original corpus with its maintained native entry. All eight local compile/link/package processes exited 0 and published fresh private manifests. A corrected independent postvalidation then exited 0 after rehashing all artifact bodies/stages and running 36 scoped host inspection processes. No PS5-target program or GPU workload was executed.

The [structured proof](pc-next-v03-complete-link-proof-20261023.json) sets `completed_artifact_links=8`, `total_profiles=4` and `artifacts_rehashed=true` only after the actual final snapshot passed. The branch is `pc-next/v03-complete-link-proof`, controlled by `0d52e6842047439df5348883c809e2579a07f441`. Tracked changes are this report pair; private binaries, complete commands, logs and absolute host paths remain under `.local`.

| Profile | Fixtures | Driver build source |
| --- | --- | --- |
| `offline-integrated-control` | minimal, corpus | `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3` |
| `offline-integrated-vector-bounded` | minimal, corpus | `f8a8c2a8fd76b9879052812320141f6573d36b39` |
| `offline-integrated-vector-h3` | minimal, corpus | `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3` |
| `offline-integrated-vector-h3-recompute` | minimal, corpus | `f8a8c2a8fd76b9879052812320141f6573d36b39` |

The control and vector-H3 profiles retain build source `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3`; bounded/recompute retain `f8a8c2a8fd76b9879052812320141f6573d36b39`. These are separate from artifact-link validator revisions: `162df635` for the original control/minimal, `17c07c9` for the other first-four artifacts and `fd6574c` for the last four. The wrapper and corrected corpus code used by the last four are identical to the maintained `17c07c9` implementation. Exact profile/archive/cache/compiler/adapter and named source hashes are retained per pair.

| Corrected postvalidation | Actual count |
| --- | ---: |
| Distinct artifact bodies, counted per artifact tree | 232 |
| Stage files, included in that body count | 152 |
| Wrapper-generated input entries relocated and rehashed | 96 |
| Raw PIE bounded structural checks | 8 |
| Upstream converted-ELF/application-SELF checks, each `StaticErrors: 0` | 16 |
| Host application/runtime SELF checks, each `integrity: valid` | 16 |
| Scoped ABI `llvm-nm` inspections | 4 |
| Exact profile/cache/ABI bindings recomputed | 4 |
| Ordered pristine-to-first/final archive comparisons, each 704 members | 8 |

The exact four-profile by two-fixture matrix, unique canonical completed-manifest paths, and per-row profile/fixture/profile digest/build source/archive/link-validator identities were admitted before tools. Artifact paths were re-derived from known completed locations. Retained staging strings were used only to relocate the proven original transaction prefix. File-body, title marker, parameter identity, complete stage/fixture/SDK/header/source inventories, exact two-stage cache binding and generic ABI 3 source/object/ELF/strong symbols were checked. Historical unconsumed source differences retain original/current hashes; existing current files remain in final drift controls.

The reviewed private checker uses full immutable entry/final snapshots and checks only actual consumed inputs around each static process. It executes the canonical tool/validator/artifact paths being hashed. PATH and CWD are fixed to controlled canonical directories. Tool-adjacent DLL directories, including empty sets, and each selected local DLL directory are checked before/after use. All eight original manifests retain four compiler-package DLL pins; those are compared exactly. Eleven current LLVM-directory DLLs are separately fixed by name/hash, including seven additional directory DLLs. No original DLL pin is reported missing.

The [guard proof](pc-next-v03-postvalidation-guard-proof-20261023.md) records 57 normal and 57 optimized CPU fixture methods, 47 explicit new mutation rejections per run and an actual owned-junction retarget per run. Independent review passed the frozen checker/helper/fixture hashes before this corrected run. The earlier [first-four link](pc-next-v03-first-profiles-link-proof-20261023.md) and [first-four postvalidation](pc-next-v03-first-profiles-postvalidation-20261023.md) records remain historical. They did not establish the complete NM/SELF adjacent-DLL/CWD before-use closure now required. The corrected run re-inspected all eight artifacts under that closure without relinking or recompiling them.

The original finite-macro and capacity-exhaustion link failures remain retained and excluded from passing counts. The [native-entry finite fix](pc-next-v03-corpus-sdk-finite.md) preserves finite rejection without changing the original corpus or SDK. Every resumed start recorded at least 4 GiB free and no more than two local links ran together. Original native-client rollback artifacts and shared SDK/vendor/toolchain inputs were not modified.

Windows system DLLs and Python standard-library/extension files outside captured executable-adjacent DLL inventories are outside the cryptographic scope. This does not establish hermetic host execution or elimination of every filesystem race. Persistent caches remain disabled. PS5 connections/health queries, deployment, target-native/GPU execution, network and CI were zero. These PC artifact gates establish no GPU speedup, native correctness/stability, full-client quality, client-adapter compatibility or runtime qualification.
