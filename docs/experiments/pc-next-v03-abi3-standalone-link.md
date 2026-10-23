# V03 follow-up: bound the local standalone artifact link

Control: `5e0637cf9cd12ed3cfbfbe6c89b5b27dd4c83daf`. Independent branch:
`pc-next/v03-abi3-standalone-link`.

`driver/mesa/build_standalone_artifact.py` supplies the previously missing
maintained link gate for the original minimal fixture and the independent
corpus. It validates a completed two-stage development profile before calling
the existing `benchmarks/vulkan_minimal/build.ps1` local compiler, linker,
packager and static inspector. It accepts no deployment, execution, network,
CI, custom source, extra archive or arbitrary link-option mode. It never calls
the generated native artifact. Its only writes are in a fresh, transactional
directory below this checkout's ignored `.local` tree. Failed staging and build
logs are retained without publishing a completed result.

The caller must select the exact profile name, lowercase profile-manifest
SHA-256 and build-source revision. The gate binds both actual archive hashes,
the pristine pinned Mesa identity, clean build source, full fresh canonical
compiler inventories, selected patches/defines, physical-device source proof,
generated UUID patch, capability profile and exact generic adapter identity.
The actual adapter must be the unique selected member in matching 704-member
archive layouts, have ABI 3 sources/object/ELF architecture and strong checked
cleanup/error symbols, and be unchanged between stages. SDK dependencies used
by the driver must match the SDK supplied to the standalone link. Persistence
and all native-execution/profile-activation flags must remain disabled.

Completed inputs are re-derived from `first-stage`, `second-stage`,
`generic-adapter.private.json` and `cache-identity` under the selected profile
directory. Recorded command paths from old atomic staging are not followed.
The artifact manifest separately records the earlier build-source revision and
the link-validator revision; adding this newer validator does not require the
earlier build to have used the same tooling commit.

The original minimal files are copied unchanged into private staging. The
corpus staging contains the unchanged `corpus_runner.c` plus the maintained
`standalone_corpus_native.c` entry as `main.c`. That entry resolves the archive's
public `vk_icdGetInstanceProcAddr` and device dispatch interface, instead of
assuming a desktop loader supplies exported `vk*` symbols. Missing entries fail
initialization before submission. Existing corpus fencing, barriers, exact
readbacks and uncertain-completion retention remain in the original source.
No benchmark or application source is edited.

Source/build-script identities, named host tools, the compiler package closure,
public SDK target/Vulkan inputs, explicit packager DLL directory, licenses,
archive/profile/adapter proofs and generated artifacts are hashed before use
and rechecked at process/publication boundaries. Public SDK, Mesa vendor and
toolchain inputs are read only; the existing builder writes generated headers,
objects, stubs, ELF, SELF and provenance only under its private output directory.
Absolute host paths and all binaries remain in ignored private manifests. This
is a named local input/tool boundary, not a claim to hash operating-system DLLs
or arbitrary dynamically loaded plugins.

Fifteen CPU unit tests passed normally and under `python -O`. Synthetic ELF/ar
fixtures test completed-location recovery, profile/digest/revision mismatches,
archive/source/SDK drift, ABI 2 and source escapes, weak/unrelated exports,
disabled flags, generated-patch/source proof drift, post-tool changes, exact
source staging, complete corpus entry coverage, fixed local-only arguments,
failed-tool log retention without publication, and rejection of a builder
claiming deployment, execution or the wrong target. These tests mock host
processes; they do not count as an actual native artifact link. The staged
corpus entry also passed an actual host Clang C11 `-O2 -Wall -Wextra -Werror
-fsyntax-only` check against public Vulkan headers. Private syntax staging:
`.local/standalone-bridge-syntax-001`.

Example, after a newly completed profile is published atomically:

```powershell
python -X utf8 -B driver/mesa/build_standalone_artifact.py `
  --profile-build <completed-development-profile-directory> `
  --profile <exact-profile-name> --expected-profile-sha256 <lowercase-manifest-hash> `
  --expected-build-revision <exact-build-source-commit> --fixture minimal `
  --workspace-root <workspace> --sdk-root <matching-public-sdk> `
  --clang <matching-profile-clang> --vulkan-headers <public-Vulkan-include> `
  --glslang <matching-local-glslang> --native-tool <reviewed-host-packager> `
  --cleanroom-libc <reviewed-cleanroom-libc> --powershell <local-pwsh.exe> `
  --out .local/abi3-minimal-control
```

Use `--fixture corpus` and another fresh output directory for the corpus. Its
shader/reference binary files are separate corpus inputs for a future authorized
execution; this gate builds the runner and does not execute it. Successful local
ELF/SELF linking and static inspection must be recorded separately for each
completed profile/fixture pair. Those actual links are pending the root's four
new profile builds; no historical artifact is substituted for that evidence.
No PS5 connection, native execution, network, application change or CI occurred.
No hardware correctness, speed, client-adapter compatibility or native
qualification is established. Persistent caches stay disabled.
