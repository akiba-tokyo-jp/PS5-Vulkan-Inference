# A01: complete fresh PC archive rebuild

Frozen clean compilation source: `f8a8c2a8fd76b9879052812320141f6573d36b39`.
Mesa: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`. Verification branch: `pc-next/a01-full-archive-results`;
coordinator: `pc-next/a01-parallel-complete-archive`.

All **704 member occurrences** were freshly cross-compiled in 4
independent objects-only shards. All children exited zero. Their exact disjoint
strided union covers the original archive, including duplicate names. A single
final archive preserves the complete ordered occurrence inventory and every
body equals its corresponding compiled object. 697
bodies differ from the pristine archive. The final archive SHA256 is
`57f8926bd2c1181b93933609ac40622a126f53de1c5abbf9104601ee1af62848`; the original remains `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`.

The first aggregate index operation failed because unpadded BSD extended member
names placed some ELF bodies at invalid offsets. All four fresh compilation
shards had already completed successfully. The independent
[archive alignment correction](pc-a01-archive-body-alignment.md), at clean source
`44db53271607d6a2cee6b4334eff219ba3499f1b`, pads the stored names to align each
ELF body. The completed shard manifests, every object and every recorded input
were revalidated before and after assembly. The recovered archive indexed
successfully with **zero new compiler invocations during reassembly**. The
failed original aggregate and its index-error evidence remain separate.

Every final command requests complete `-MD` dependencies. The dependency closure
pass histogram is `{1: 704}`, with 704 actual
compiler invocations and 463070 explicit dependency
file-hash checks. Control/package contents and shard dependencies were rechecked
at aggregate boundaries, including the separate recovery. Per-invocation toolchain metadata checks do not amount
to a full OS/system-DLL snapshot. All shard objects were prepared in this fresh
run; failed earlier objects were not reused. See the [JSON report](pc-a01-full-archive-results.json)
for exact manifest, source, archive, compiler-package and command identities.

The [earlier capacity failure](pc-a01-interrupted-full-build.md) remains a failed
attempt. Only closed reconstructible generated aggregate archives were removed;
their objects and evidence were retained. This coordinator requires at least
4 GiB free before launch; the recovery independently checked its assembly-space
budget and recorded 4804087808 free bytes before assembly.
Its [manual build guide](pc-a01-parallel-complete-archive.md) describes its checks.

This control rebuild establishes full source-closure feasibility. The four
explicit combined profiles have separate two-stage builds, ABI 3/cache binding,
and standalone link/package checks. No native performance or numerical claim
follows from compilation. PS5 connections, target execution, application changes,
persistent-cache activation and CI were zero.
