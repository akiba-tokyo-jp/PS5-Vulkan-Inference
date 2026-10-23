# C10: bind both stages to the same semantic compiler inputs

The earlier second-stage gate compared patch hashes, experiment defines, the
compiler executable and the base archive, but accepted changed SDK/generated
headers or ordinary compiler flags. The new preparation schema and identity
logic version reject that drift before accepting a profile UUID.

Preparation requires a pristine pinned build with fresh, complete compiler
dependency inventories and verifies the canonical-input digest. Stage one must
already compile the patched physical-device translation unit. The generator
reads its actual completed source overlay, checks it against both recorded
source-hash slots, and retains the source as `physical-device-before.private.c`
beside the generated patch and preparation manifest. Its existing copyright
and license notices remain in that private source copy.

Verification reads the retained first-stage source and the actual second-stage
overlay. It reconstructs exactly the generated UUID insertion and verifies its
diff digest and resulting source hash. It changes only the corresponding
physical-device hash in the retained dependency and patched-source inventories,
then requires exact equality with the second-stage canonical inputs. SDK and
generated headers, all other source hashes, dependency sets, ordered commands,
compiler profiles, flags, defines, compiler identity and archive base must match.
Both input digests are checked. No path or entire translation unit is broadly
excluded from comparison.

The explicit cache-profile label may differ from the builder's `custom`
compiler-profile label; each remains bound in its own role. Historical v1
preparations are rejected and must be regenerated. The verifier CLI retains its
two manifest arguments and locates both source proof files beside those build
artifacts. Do not discard the retained first-stage source before verification.

Twelve focused test methods pass normally and under `python -O`. They include
SDK/generated-header drift, added/removed dependencies, unrelated source edits,
fast-math/optimization flags, profile/define/compiler/base drift, missing/stale
inventories, changed physical source beyond the insertion, forged patch hashes
and missing source proof. Rejected cases recompute their input digests where
appropriate, so rejection does not merely rely on stale metadata. The valid
two-stage fixture passes with the distinct profile labels intact.

This follow-up changes only offline preparation/verification and tests. It does
not enable persistent caches, relink a client, cross-compile or execute a driver,
access a console, use the network or start CI. Root composition must generate
and verify a fresh real two-stage build. Native UUID/cache compatibility remains
unqualified and persistence remains disabled.
