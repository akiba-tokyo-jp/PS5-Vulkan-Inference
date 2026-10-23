# A04 follow-on: checked cleanup ABI 3

Status: source implemented; actual validator and manifest PC checks passed.
Prerequisites: A04 ABI 2 source and M04 transactional cleanup
(`0010-ps5-transactional-memory-cleanup.patch`, implementation `3069a2a`).

The successor adapter contract uses ABI 3, requires the checked-cleanup capability
and exposes the three checked cleanup function pointers. Runtime initialization
rejects missing pointers or the previous smaller ABI 2 structure. The generic
adapter references M04's actual symbols, so it cannot compile/link without the
checked interface. The offline archive inspector additionally requires strong
definitions of all three methods and verified source/object provenance.

Fifteen actual-validator CPU cases cover the original address/initialization
contract, missing cleanup capability and each null cleanup method. Manifest
checks cover generic and client adapter declarations, malformed fields, missing
symbols and changed sources, normally and under `python -O`. Six manifest methods
also reject weak exports, unrelated members and incompatible ELF architectures. This is interface
verification; M04's allocation/unmap failure fixtures establish cleanup behavior
separately. Existing client objects remain unqualified and are not switched.

Any native client must implement all ABI 3 methods with its required allocator
and address ownership before relinking. Preserve legacy void wrappers for old
callers and keep the exact old archive for rollback. A manifest alone does not
prove that an adapter's cleanup implementation is correct. No PS5/CI action or
runtime activation occurs here.

The final platform subset with M04/M05 cross-compiles on the PC and its actual
generic adapter member passes ABI 3 source/object/strong-symbol inspection.
Archive SHA-256:
`d5e70e4b2f99941bb292cebe6ed5348107014d044c8966914231ffbc3dc78606`.
This is a PC artifact, not native runtime qualification of the generic or a
client adapter.
