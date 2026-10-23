# A04: versioned platform adapter contract

Status: implemented, PC CPU checks passed; console qualification prohibited.
Control: `87aa9c6`, with Q08's shared fault callback and Q09's state handling.

`0008-ps5-versioned-adapter-contract.patch` defines ABI 2 independently of the
allocator implementation. Queue initialization rejects incompatible ABI, size,
capabilities, address window, page size, or GPU address width before platform
initialization and allocation. `radv_ps5_platform_get_contract` is a strong
symbol, so an old client adapter cannot silently satisfy this interface. The
existing callback symbol remains required. The generic implementation reports
its contract; this does not qualify the client's preserved native object.

`platform_contract.py` checks adapter object and source hashes, exact member
selection, defined ABI symbols, address contract and disabled persistent caches.
It reads local archives and local sources only. Every client relink must supply
this manifest and successful validation. A manifest is an attestation of the
adapter's implementation; symbol presence alone does not prove its semantics.

Four Python test methods pass both normally and with `python -O`, including two
adapter kinds and nine malformed manifests. Eleven CPU cases compile and execute
the actual runtime validator with two adapter descriptions and rejected fields.
These checks do not load a GPU driver or call a console service.

M04's checked-cleanup interface requires an additional capability and strong
cleanup symbols in the cumulative integration. An adapter without those methods
must not be linked to BO policy that requires checked cleanup. The legacy adapter
and exact old client archive remain rollback artifacts. No active client has
been switched, and no inference speedup is claimed.
