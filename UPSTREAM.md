# Upstream provenance and attribution

PS5 Vulkan Inference is an unofficial downstream derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). It retains the
upstream Git history and builds its inference-driver work on that foundation.
The GitHub repository is independently hosted outside GitHub's formal
fork-network metadata; descriptive derivation and explicit attribution are
recorded below.

## Source chain

| Source | Contribution and boundary |
| --- | --- |
| [PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) | Original Vulkan drivers, hardware probes, native tools, graphics regressions, historical records |
| [PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa) | PS5 Mesa/RADV port, NIR/ACO integration, PS5 winsys |
| [ps5-native-app-boilerplate](https://github.com/blackbearreloaded/ps5-native-app-boilerplate) | Native application foundation and runtime-generation tooling inherited through upstream |
| [ps5-payload-dev/sdk](https://github.com/ps5-payload-dev/sdk) | Public homebrew SDK; preserve its applicable license and fork provenance |
| Mesa, LLVM, Khronos, and the other projects in [NOTICE.md](NOTICE.md) | Their respective compiler, runtime, specification, and tooling contributions |
| This downstream | AI optimization specifications, experiment separation, completion patches, bounded inference qualification, and this documentation |

The imported PS5_Vulkan revision is
`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`. The qualification's PS5_Mesa pin is
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`; the recorded native SDK fork pin is
`b83202be73e930050e00de0f1b4d9ec46c0391bf`. A pin identifies an input, not
proof of compatibility for every application or console revision.

## Attribution rules

Name Mihawk-99 for the upstream PS5 Vulkan/RADV port and BlackBearReloaded for
the inherited boilerplate contributions identified by their source notices.
Do not describe upstream graphics or CTS runs as this downstream's measurements.
Do not describe MOSS application optimizations as driver changes. The
[qualification report](docs/experiments/submit-wait-qualification.md) identifies
the narrow downstream comparison and its failed acceptance gates.

This repository is not an official Sony, AMD, Khronos, Mesa, or upstream-author
release. Product names identify compatibility targets and their respective owners.
No proprietary SDK or extracted runtime implementation is a dependency of this
documentation or a newly distributed artifact.

## Historical documentation

The maintained documents have been rewritten in English for this derivative.
Historical upstream pages now have attributed summaries, local evidence links,
and immutable source references. Their full original narratives remain in
[the imported upstream snapshot](https://github.com/mihawk-99/PS5_Vulkan/tree/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed)
and retained Git history. Machine-readable captures, command streams, checksums,
queues, and legal notices are not rewritten as new measurements.

Downstream qualification evidence originates at
`b52300a7995c40eed5763409673c8c4a024a204f`. Copying its selected JSON into the
documentation branch does not merge the experimental implementation or create
new test evidence.

## Licenses

Keep the original GPL-3.0-or-later source notices, Mesa MIT terms, broker
LGPL-2.1-or-later exception, and other third-party terms described in
[NOTICE.md](NOTICE.md). The text of [LICENSE](LICENSE) is unchanged. Independent
downstream hosting does not replace these licenses or authorize removal of
attribution.
