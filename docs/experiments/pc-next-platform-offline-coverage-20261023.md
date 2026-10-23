# Platform lane: PC follow-on coverage, 2026-10-23

All 11 assigned candidates now have executable PC checks. Fifteen independent
verification units use separate `pc-next/*` branches with explicit parent
controls. The machine-readable
[coverage ledger](pc-next-platform-offline-coverage-20261023.json) records exact
commits, controls, private artifacts, implementation scope, and remaining gates.
Code control starts at `197d11e`; final verified code is `51169e6`.

The integrated local utility suite passes **143 tests in normal Python and
143 tests with `-O`**. These counts include existing guard tests; they are not
286 different tests or GPU measurements. Manual commands:

```
python -B -m unittest discover -s driver/mesa -p test*.py
python -B -O -m unittest discover -s driver/mesa -p test*.py
```

| Candidate | Implemented PC scope | Final evidence | Remaining boundary |
|---|---|---|---|
| A02 | Production transaction/failure guards | 11 filesystem/exception tests per mode | Full archive publication is A01 integration |
| A03 | Production environment and compiler-implementation closure; actual Windows identity matrix | 14 provenance, 8 closure, 7 compiler-driver tests per mode; 5 actual CPU compile/link/run cases; static installed package capture | Other OS/SDKs untested; system DLLs unhashed; runtime plugins unqualified |
| A06 | Actual isolated Git exact apply, forward port, conflict, explicit update | 4 Git cases, 3 compiled CPU semantic oracles, 4 rejected invalid plans per mode | Synthetic source fixture does not qualify a changed Mesa pin |
| V03 | Bounded independent corpus and real runner linked to explicit CPU Vulkan service stubs | 20 process cases per mode, 7 CPU reference tests per mode, 13 prepared CPU cases, 5 validated actual shaders | No usable host Vulkan device; no GPU arithmetic/timing claim |
| Q11 | CPU queue lifetime/dependency reference | 11 tests per mode, 1,024 lifetimes, 1,500 dependency links | Native async queues, shader ABI and overlap are unsupported |
| X01 | Explicit public backend admission and CPU dependency reference | 5 tests per mode | No standalone AGC shader runtime; complete synthetic contract never enables execution |
| X02 | Bounded ELF64/AMDGPU structure inspector and runtime admission | 7 tests per mode | No HIP/HSA/KFD runtime, loader or qualified target ABI |
| X03 | Owned narrow source-to-GLSL elementwise port | 4 tests and 4 actual host/IR kernel cases per mode, 1,025 outputs per kernel | No CUDA runtime/binary compatibility; native GPU qualification pending |
| X04 | CPU owned I/O/completion and real bounded zlib decode | 6 tests per mode | No SSD/DMA/hardware-decompression API; phase costs are injected assumptions |
| X05 | Shared independent quality/corpus/driver-selector contract | 7 tests per mode | Application algorithms, residency and KV layout stay client-owned |
| X06 | CPU partition/message/failure/cost model | 6 tests per mode, exact 2/4-worker reference outputs | No network transport, distributed GPU memory or measured scale-out benefit |

Additional actual compiler checks compare raw relocated object bytes and
separate changed flags, defines, and header identities. Installed toolchain
capture includes the launcher, actual implementation, recursive package-local
PE DLLs, configuration and resource headers. Full content hashes protect global
boundaries; per-unit toolchain metadata checks have their stated weaker scope.

The host Vulkan loader admission attempt returned `-9`
(`VK_ERROR_INCOMPATIBLE_DRIVER`) and no devices. V03 therefore executes only
CPU service stubs, whose dispatch is a deliberately labeled one-word byte copy;
it never runs a shader. X03 compiles actual Vulkan SPIR-V and compares original
and translated host arithmetic against an independent FP32 oracle, without
executing that shader. CPU models and valid artifacts must not be reported as
working native AGC/HIP/CUDA/I/O/distributed backends.

Native adoption requires public usable ABI implementations, fault/ownership
review, fresh composed cross-compilation, independent numerical admission,
and separately authorized hardware performance/stability tests. Those gates
are not waived by a passing CPU fixture. No speedup is estimated as achieved.
The historical failed LLM quality gate remains failed and was not rerun here.

No PS5 connection, status query, execution, deployment, application change or
relink, network, push, or CI occurred in this lane. Persistent shader/pipeline
caches remain disabled. Earlier failed fixture outputs remain private staging;
successful artifacts are published only after their checks. Roll back an
individual verification branch to its recorded parent control without changing
the existing Vulkan execution path or application executables.
