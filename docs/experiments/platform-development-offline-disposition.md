# Platform and qualification development disposition

The [structured ledger](platform-development-offline-disposition.json) records
A04-A06, C10-C11, V01-V03 and X01-X06 with exact branches, implementation commits,
source patches, host check counts and remaining boundaries. The owner prohibits
console access and CI. Every observation in this work is source, CPU, shader
compilation/validation or PC cross-compilation evidence.

The cumulative platform build changed exactly seven archive members (device,
physical device and the five PS5 winsys translation units), preserving all other
occurrences. Its offline archive SHA-256 is
`3a7668ef1f5f1bb0543831b85527fedbfd089387704b52db22039803f0e88aa4`.
This proves the source closure compiles; its example cache seed was prepared
before subsequent changes and is deliberately not a final release identity.
Generate and verify C10 again from the final integrated first stage. ABI 3's
M04-dependent cleanup extension also needs the final cumulative compile.

The subsequent ABI 3 platform subset includes M04/M05, compiles all seven
affected units, and preserves every other archive occurrence. Its archive is
`d5e70e4b2f99941bb292cebe6ed5348107014d044c8966914231ffbc3dc78606`.
The actual generic platform member passes ABI 3 source/object provenance and
strong-function-symbol validation. Both telemetry-enabled native translation
units additionally cross-compile on the PC. This subset has no generated cache
identity and is not the final queue/compiler/memory integration. Final C10
preparation and its second-stage gate remain required after that composition.

The alternatives are retained rather than silently counted as implemented.
Direct AGC already exists at the submission layer; a new backend needs a public
compute/ownership contract. ROCm/HIP lacks the native KFD/HSA equivalent. CUDA
source translation does not supply that missing runtime. SSD/decompression is a
separate public IO contract, and application graphs/multi-console distribution
belong to client or transport work. Each ledger item states an admission gate.
No private SDK, unsupported ISA, invented matrix unit or speculative native
backend is introduced.

Successful offline checks do not establish speed, Vulkan conformance, quality
or current client activation. Existing failed LLM reference gates and unresolved
tail/lifetime results remain visible in the historical reports. Persistent
shader and pipeline caches stay disabled throughout.
