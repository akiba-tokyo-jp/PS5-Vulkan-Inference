# V03: first four completed artifacts rehashed and statically revalidated

All four artifacts from the [first-two-profile link proof](pc-next-v03-first-profiles-link-proof-20261023.md) passed fresh local postvalidation. This closes the additional static and ordered-archive checks that were pending in that historical report; its original measurements and failures remain unchanged. No artifact was rebuilt, relinked or executed.

The evidence branch is `pc-next/v03-first-profiles-postvalidation`, controlled by `c567db86e06d1ba36c029fa23ca7837d02c84f79`. The [structured evidence](pc-next-v03-first-profiles-postvalidation-20261023.json) binds the exact private result and checker hashes, each original artifact manifest/body hash, and the unchanged build/validator revisions. The two driver profiles still bind build source `ba2fab8f0b0f5512e93ebf41dc81c6dcb7e0dba3`. Tracked changes are confined to these two new documentation files.

| Check | Completed count |
| --- | ---: |
| Fixture/profile artifact pairs | 4 |
| Unique artifact bodies rehashed, counted separately per artifact tree | 116 |
| Stage files rehashed, included in the body count | 76 |
| Wrapper input-manifest generated entries safely relocated and rehashed | 48 |
| Bounded raw PIE structure checks | 4 |
| Upstream converted-ELF/app-SELF static checks, each `StaticErrors: 0` | 8 |
| Host app/runtime SELF integrity checks, each `integrity: valid` | 8 |

All original completed manifest hashes match the first proof. Known completed output paths were re-derived; retained `.partial` strings were only used to map bounded transaction-local source/output inventories into their completed trees. The checker rehashed every fixed artifact body and every generated body listed by either wrapper/native provenance. Stage path, file-set, size, hash, title marker and parameter identity checks passed, rejecting escapes, duplicates, symlinks and unexpected/missing files. Raw x86-64 PIE program-header tables and segment bounds were checked before the existing upstream static inspector checked the converted ELF and application SELF. The GPL notice from Mihawk-99's `tools/inspect.sh` was preserved in its exact extracted Python validator. The reviewed host packager inspected both the application SELF and copied clean-room runtime SELF.

Production profile binding was rerun for both exact supplied profile-manifest hashes, actual first/final archives, compiled patched sources, cache seed and two-stage semantic validation, public SDK dependencies, and the strong generic ABI 3 adapter symbols/source/object. Exact profile/archive/cache/ABI binding passed for each artifact. Both first and final archives also match the pristine archive's 704 ordered `(member name, occurrence)` keys using the root archive-layout checker introduced in `1a31fa577df21aa6aab4784c85f6d2638d6adda0`; member-set equality alone was not used for this additional gate. Immutable inputs were rechecked around the static tool processes and before result completion.

The initial private postvalidation attempt stopped at host SELF inspector startup because it omitted the existing builder's process-local DLL directory. Its empty output and private directory remain retained, and it is excluded from completed counts. The fresh passing attempt snapshots the same DLL inputs and sets only the child process tool directories already used by the builder. None of the four artifact bodies changed.

Persistent caches remain disabled. PS5 access, deployment, target-native/GPU execution, network, CI and application changes were zero. These are local artifact gates and establish no native correctness, speed, stability, client-adapter compatibility or runtime qualification. The later bounded/recompute profile artifacts remain outside this four-artifact proof.
