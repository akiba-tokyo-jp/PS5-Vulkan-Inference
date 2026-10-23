# V03: four local artifact links for the first two profiles

All four minimal/corpus fixture pairs for `offline-integrated-control` and `offline-integrated-vector-h3` completed local compilation, ELF linking, development SELF packaging and static inspection. Each wrapper process exited 0 and atomically published its private proof. These are PC artifact gates; no native program or GPU workload was executed.

The exact driver build source is `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3`, with pinned Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0`. The original control/minimal pair used validator `162df635c21c3459279e62a3410047e5e11ffe6d`; the other three used corrected entry/validator `17c07c9d9d78d8f9727361fedabd55dd525004c6`. The [structured proof](pc-next-v03-first-profiles-link-proof-20261023.json) records exact profile/archive/cache/adapter/compiler/source identities, artifact hashes, private manifest hashes and these distinct revisions. The evidence branch is `pc-next/v03-first-profiles-link-evidence`, controlled by `17c07c9`.

| Profile | Fixture | Private output | Published proof SHA-256 |
| --- | --- | --- | --- |
| `offline-integrated-control` | minimal | `.local/v03-link-control-minimal-001` | `16a5f75c7eafd1bc0ac2bbe982a46099fc21ece44a35783363e3e1277d5aa8e6` |
| `offline-integrated-control` | corpus | `.local/v03-link-control-corpus-002` | `257d7e7c3cd66ce0f6500c738d4588d5c88c44e0acfde1328739a097eb1552f1` |
| `offline-integrated-vector-h3` | minimal | `.local/v03-link-vector-h3-minimal-002` | `468ad32b6fd40eba746f1fcce02e9cd6f9351e229ed491645c28dbc1a0923c97` |
| `offline-integrated-vector-h3` | corpus | `.local/v03-link-vector-h3-corpus-001` | `11a5c708180594882d00c8ae04fcd68fd3f93e0d491a2926eeaea0d6bf5ffdb2` |

The [maintained wrapper](pc-next-v03-abi3-standalone-link.md) bound the supplied completed profile hashes, both actual archives, unique generic ABI 3 adapter source/object/ELF and strong checked symbols, exact two-stage cache identity and matching public SDK dependencies. Input snapshots were checked before and after the host builder and before publication. The archive inventory contained 704 members. This wrapper checked member sets and adapter uniqueness; separate root artifact/member-order postvalidation remains pending and is not replaced by this report.

Each pair produced `llvm-pie.elf`, converted `eboot.elf`, a development `eboot.bin`, copied reviewed clean-room libc, a stage manifest and static SELF inspection. The full hashes are in the JSON. Binaries, logs, complete provenance and absolute host paths remain private. SDK, vendor sources, toolchains, original/native-client rollback artifacts and active applications were not modified.

The original control/corpus attempt stopped at the pinned SDK finite macro diagnostic. The [native-entry compatibility fix and independent regression](pc-next-v03-corpus-sdk-finite.md) preserve finite rejection without editing the original corpus or SDK. The original vector-H3/minimal attempt stopped because C: filled during linking. Both incomplete attempts, their sources, objects and logs are retained at the private directories recorded in the JSON and are excluded from the four passing gates. Only explicitly authorized closed old generic PC aggregate archives were removed for capacity; their manifest/source/object evidence and a hash/byte audit were preserved. The three resumed starts each had more than 4 GiB free; their observed byte counts are recorded. No extra aggregate or failed-artifact deletion occurred here.

The later bounded/recompute profiles were not supplied for this report and are not counted. All PS5 connections/health queries, native execution, deployment, network and CI were zero. Persistent caches remain disabled. These artifact successes establish no GPU speedup, native correctness/stability, client-adapter compatibility or runtime qualification.
