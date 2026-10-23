# Offline integration of the driver architecture candidates

This branch combines the independently recorded queue, memory, adapter,
compiler, cache-identity and measurement candidates. It does not activate a
driver in an application or qualify a new native release. PS5 access and CI
are prohibited; persistent shader and pipeline caches stay disabled.

The historical `cumulative-idle` profile remains available unchanged. The new
manual recipes in `driver/mesa/development_profiles.json` are explicit:

| Recipe | Compiler choice |
| --- | --- |
| `offline-integrated-control` | Historical scalar H1 and general H3 |
| `offline-integrated-vector-h3` | Vector half selection with historical H3 |
| `offline-integrated-vector-bounded` | Vector half selection with bounded LICM replacing H3 |

All three include the new runtime candidates and the idle fast-path context
adaptation. General H3 and bounded LICM are alternatives. Unknown ISA, native
async compute, HIP/CUDA compatibility, application graph changes and persistent
caches are absent. Q05's checked-capacity follow-up is mandatory; patch lifecycle
validation rejects its omission, conflicting mechanisms, unknown patches or
changed patch digests.

`build_development_profile.py` prepares two stages in a fresh private output
directory. Stage one compiles the complete selected dependency closure. Its actual
generic platform object must pass ABI 3, ELF architecture, strong-symbol and
source/object digest checks. This does not qualify a preserved application-native
adapter. Before any future application relink, that exact adapter must satisfy
the same contract and relink provenance requirements independently.

The completed first-stage compiler inputs, capabilities, explicit recipe and
generic adapter identity derive the generated cache UUID insertion. Stage two
rebuilds the exact source/define selection plus that insertion. Verification
permits only the proven physical-device UUID source change and rejects all other
compiler command, profile, header, SDK, generated-input, compiler or patch drift.
Preparation inputs and build tools are also captured before use and checked
throughout the transaction. Failed private staging is retained without publishing
a completed output.

Manual preparation example (replace placeholders with the pinned local inputs):

```powershell
python -B -X utf8 driver/mesa/build_development_profile.py `
  --mesa-source <pinned-mesa> --compile-commands <native-compile-database> `
  --archive <pristine-generic-archive> --llvm-ar <matching-llvm-ar> `
  --dependency-report <captured-valid-ninja-dependencies> `
  --profile offline-integrated-vector-h3 --out .local/vh1
```

This runs manual PC cross-compilation and CPU validation only. It performs no
deployment, console connection, application link, GPU execution or CI. The
optional `--telemetry` selects a distinct identity and the explicit diagnostic
define; it is absent by default. Local binaries, manifests and source overlays
must remain private. The final coverage report records actual completed runs
separately from these reproducible recipes.

Keep the fresh output path short on Windows: nested atomic staging names and
captured patch names can otherwise reach Git's path-length limit before
compilation. Failed staging is retained; use another fresh output directory.

Native admission remains a later, separately authorized stage: begin with the
independent standalone corpus, exact artifacts, output/numeric comparisons and
bounded synchronization/memory tests. Accept source benefit without making MOSS
generation time the sole criterion, and retain each independent rollback branch.
No current application executable or service is claimed to use these candidates.
