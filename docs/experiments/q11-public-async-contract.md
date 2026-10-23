# Q11: public asynchronous-compute admission boundary

Status: public contract inventoried; a new engine backend is blocked by missing
public lifecycle/submission/visibility contracts. This is not an implemented
async backend and does not assert that PS5 hardware lacks asynchronous compute.
The existing serialized backend is preserved.

`check_async_contract.py` reads the public SDK AGC declaration and the exact
candidate winsys sources without loading a driver or opening a device. The
manual inventory found ten declared AGC entry points, including graphics DCB
submission and the required suspend point, and no declared compute queue or
compute submission entry point matching the reviewed interfaces. Winsys declares
one physical graphics ring; the submission function accepts `AMD_IP_GFX`.
Multiple Vulkan logical queues do not establish independent engine overlap.

The inspected public AGC header SHA-256 is
`fdcdb4a4a2564e33cfb62e3b9cc218f511a61dd86522e49ba75d8ce6c28e492c`.
Its third-party legal notices remain intact. Private inventory evidence:
`.local/q11-public-contract-001.private.json`. Candidate source baseline: Q12
with Q04/Q05/Q06 and M04/M05. No console access, native execution or CI occurred.

Before an optional backend can be implemented, independently document public
queue creation/destruction ownership, compute submission descriptor and packet
legality, cross-engine synchronization/cache visibility, address/mapping lifetime,
and failure/teardown behavior. Unknown packet encodings or private SDK code are
not substitutes. A stub backend claiming concurrency would not complete this gate.

After those contracts exist, first implement CPU descriptor/lifetime/dependency
fixtures and a separately selected backend. Only later authorized standalone
tests may verify overlap, visibility and bounded benefit for complementary work.
Keep the current serialized route as rollback. Saturated AI kernels may gain
nothing from overlap; no throughput estimate is assigned before measurement.
