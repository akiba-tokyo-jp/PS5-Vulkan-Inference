# PS5 RADV driver experiments

These patches target PS5_Mesa, not the older `ps5vk` implementation. Keep the
unmodified archive and the exact Mesa pin as the control. Apply one patch per
improvement branch; the existing installed MOSS/LLM drivers remain the control
until their own regression gates pass.

## Idle-marker experiment

`patches/0001-ps5-skip-idle-marker-poll.patch` skips CPU cache maintenance only
when the queue's cached completion equals its submitted snapshot. Cached
completion has already been established by reading the GPU marker. Returning
that snapshot cannot signal completion of a later concurrent submission.
Pending work still flushes/reads the marker and updates completion with CAS.
The existing timeout, wait spin/sleep, barriers and ring ownership are unchanged.

The patch is MIT, matching the modified Mesa winsys. It changes no shaders or
GPU instructions. There is no application-specific model/shape condition.

Manual Windows build (no CI, no console access):

```text
python driver/mesa/build_idle_marker.py --mesa-source <pinned-Mesa-checkout>
  --compile-commands <existing-target-build/compile_commands.json>
  --archive <unmodified-release-archive> --llvm-ar <llvm-ar.exe>
  --out .local/idle-marker-build
```

Join those arguments into one command. The script validates the exact base
archive hash and source pin, applies the patch to a new local source copy,
reuses its original PS5 compile recipe, and replaces one archive member.
It checks all 704 ELF members by name and occurrence, including duplicate
basenames, and rejects any other changed member. It never modifies the source
checkout or original build. Local manifests contain private paths and stay
untracked. `benchmarks/vulkan_minimal/build.ps1 -RadvArchive <candidate>` links
the candidate into the standalone probe.

`check_idle_marker.py` compiles the actual control/candidate poll functions
into a host harness. Supply `--control-source`, `--candidate-source`, `--clang`
and a fresh `--out`. It checks idle, outstanding work, progress, a new submit
after the sampled sequence, repeated polls and 32-bit marker wrap. This
deterministic model does not prove all multithreaded interleavings.

The console gate uses exact integer readback and successful fences, then
repeated Vulkan queries of an already completed fence. Dispatch latency and
poll latency are different results; faster polling alone does not establish
faster inference. Require repeated independent/reversed-order runs, timeout
and multiqueue stress, and MOSS/LLM numerical/memory/stability regression tests
before adoption. A candidate archive is selected explicitly; default remains
the unmodified archive. Roll back by normally closing the probe, verifying
owner absence, and restoring the prior verified artifact.
