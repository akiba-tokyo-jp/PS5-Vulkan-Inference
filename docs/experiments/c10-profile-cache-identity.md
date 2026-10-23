# C10: profile-derived cache identity

Status: implemented source generator and host identity checks; native cache
compatibility remains unqualified and persistence remains disabled.

`cache_identity.py` consumes a completed pinned-source PC build with actual
compiler dependency inventory. The seed includes its compiler-input identity,
input and completed archive hashes, explicit profile, capability profile,
versioned adapter contract identity and the cache-logic version. Changed source,
headers, compiler, flags, archive, profile or adapter invalidates the seed. A
second build applies the generated patch together with exactly the first build's
patches and compiler defines. The identity object is generated from the first
stage so it does not depend recursively on its own hash. Preserve both manifests.

The generated patch feeds the identity into `radv_device_get_cache_uuid` before
hash finalization on PS5. That existing shared function supplies the pipeline
cache UUID, shader-binary UUID and disk-cache namespace. The physical-device
object must be rebuilt and preserved in the client relink. Merely writing a JSON
manifest does not change a Vulkan UUID; the patch must be compiled and linked.

Five Python methods pass normally and under `python -O`: deterministic identity,
cross-profile and adapter isolation, changed compiler/archive identity, rejected
unknown provenance, the shared UUID insertion and a stale second-stage input.
The initial A04/A05 runtime
archive was cross-compiled on the PC at
`2f17552e5d773672cbd4f0a4ae11844a4c1e64527d7d6cb8b2e26b8ba164c933`.
Its example identity is
`56f6d6e44e8c6ac7ffd0648478915a06c513fba1ca5bae1d8b2f253824992344`.
These are offline artifacts, not measured native Vulkan UUIDs or a cache-release
gate. Native same-profile/cross-profile serialization, corruption and cold-start
performance checks require new authorization.

Keep persistent caches disabled when reverting or mixing profile objects. This
work makes later cache qualification possible; no live-kernel speedup is claimed.
