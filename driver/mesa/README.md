# Shared PS5 RADV completion patches

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../../UPSTREAM.md).

## Matching source revision

`main` publishes this documentation and selected evidence. The implementation
is on `experiment/ai-submit-wait-qualification`; the measured source snapshot is
[available at its pinned revision](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/blob/b52300a7995c40eed5763409673c8c4a024a204f/driver/mesa/build_idle_marker.py). Select that branch before
using the local commands below. This guide does not merge code into `main`.

## Baseline and separate changes

The Mesa source pin is `1ba9874f478657ccf6da72ce55f0260164cc0bd0` (26.2.0), from
[mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa). These are downstream
changes to the shared PS5 winsys. Their modified Mesa source retains MIT terms;
no application-specific FFN/math or ACO/NIR code changes are part of this series.

Apply `0001-ps5-validate-completion-snapshot.patch` first. A concurrent new
submission can make the sampled submitted sequence stale before its marker is
read, leading to false wrapped completion reconstruction. Rechecking the
snapshot defers to cached completion when it changed. Both fixed variants pass
the deterministic 24-schedule model; original code fails five schedules.

Only then consider `0001-ps5-skip-idle-marker-poll.patch`, which returns cached
completion when it already equals the submitted snapshot. Outstanding work
retains the original marker flush/read path. Marker packets, barriers, timeout/
spin policy, ring ownership, allocator, precision, and instruction selection
remain unchanged. The speed path is opt-in and unadopted after failed acceptance.

## Manual archive preparation

`build_idle_marker.py` reads the exact pinned compile command, compiles a private
copy of one source member, copies the baseline archive, and replaces that member.
It does not edit the vendor checkout, deploy, or run CI. Required arguments are
`--mesa-source`, `--compile-commands`, `--archive`, `--llvm-ar`, `--out`, and repeated
`--patch`. Use a fresh repository-local output directory and preserve patch order.

| Archive | SHA256 |
| --- | --- |
| Original generic control | `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa` |
| Snapshot-fixed control | `067625939d1433f496e781fcf3f6bde83f6e2cf3c9d2a972921b2e7347d977d4` |
| Fixed plus idle candidate | `352bb02a770a68f4da5d6c834094ca6dc2f653552512cb3784ef4839bd63354a` |

The historical output filename is `libvulkan_radeon.idle-marker.a` for either
build; use manifest digests/patches to distinguish them. Compare all 704 ELF
members by name and occurrence because member names can repeat. Only
`winsys_ps5_radv_ps5_winsys.c.o` may differ.

An application-specific native archive may contain different device/allocator
members. `replace_native_winsys.py` preserves those and requires its original
winsys bytes to match the pinned generic baseline. Replacing the entire native
archive is not equivalent and can break owned-pool semantics.

## Verification boundary

The host helpers extract actual source functions and model idle/pending,
concurrent snapshot, and low-32-bit wrap schedules. They are deterministic
regressions, not every-interleaving proofs or native execution. Follow them
with the bounded native runner and unchanged-application tests.

PS5 RADV is statically linked, so qualification identifies each relinked SELF
and its source/archive/SDK/shader provenance. There is no system-wide driver
installer here. The [report](../../docs/experiments/submit-wait-qualification.md)
records exact outputs, failures, latency limits, and original-service restoration.
