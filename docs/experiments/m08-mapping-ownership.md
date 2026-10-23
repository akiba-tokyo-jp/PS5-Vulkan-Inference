# M08 imported and placed mapping ownership

This source experiment stacks on the Q09, M05 and M04 controls. The separate
M01 allocator factor can be composed without touching the mapping functions.
Mesa remains pinned to `1ba9874f478657ccf6da72ce55f0260164cc0bd0` and upstream
notices/provenance remain preserved in [UPSTREAM.md](../../UPSTREAM.md).

Patch [M08](../../driver/mesa/patches/m08-ps5-imported-placed-ownership.patch)
validates placed alias alignment and full address extent before a native map,
uses checked teardown for an unexpected alias address, and rejects new maps
after retained cleanup or queue failure. Import allocates its BO metadata
before granting GPU permissions, avoiding a permission change when metadata
allocation fails. Import does not allocate or transfer physical ownership.

| Mapping class | Ownership | Teardown / visibility contract |
| --- | --- | --- |
| Owned Direct BO | Driver owns backing and original GPU/CPU VA | M04 removes aliases/mapping and releases backing transactionally; failed cleanup remains owned until OS close |
| Imported host pointer | Application owns pages; driver owns BO metadata | Import grants CPU/GPU permissions only after metadata exists; destroy never unmaps/releases the application's pages; no promise to restore its former permissions is made |
| Placed CPU alias | Driver BO keeps original GPU VA; CPU gains a separate alias | Only owned Direct backing can be aliased; M04 checks alias removal/reservation; a failure retains the descriptor and faults the queue |
| Sparse reservation | Driver owns VA; bindings refer to separate backing | VA release is checked; this change adds no sparse coalescing or implicit completion |

Shared physical memory does not itself establish CPU/GPU visibility. Required
flushes and completion ordering remain as in the control. Imported permission
failure is not treated as authority to free application memory.

The [actual-function CPU checker](../../driver/mesa/check_mapping_ownership.py)
passed 19 scenarios covering null, zero, alignment and endpoint rejection,
metadata failure before permissions, permission failure, imported ownership,
normal/failed/wrong-address alias maps and retained original GPU VA. Four PS5
winsys units cross-compiled on the PC. Private evidence is
`.local/m08-cpu-001` and `.local/m08-native-compile-001`.

No console access, driver loading, deployment, native execution or CI occurred.
Persistent caches remain disabled. Native permission and alias behavior still
require later authorized tests; these host stubs do not qualify hardware
visibility or address aliasing.
