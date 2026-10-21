# Attribution and component notices

PS5 Vulkan Inference is an unofficial downstream derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). The original
PS5 drivers, hardware probes, native tools, and their historical documentation
remain attributed to their upstream authors. [UPSTREAM.md](UPSTREAM.md) records
the imported revision and separates downstream work from inherited work.

## Copyright and governing terms

Inherited PS5_Vulkan code and documents identify Copyright (C) 2026 Mihawk-99
under GPL-3.0-or-later where their file notices say so. Original
ps5-native-app-boilerplate contributions identify Copyright (C) 2026
BlackBearReloaded under GPL-3.0-or-later. Files derived from both retain both
holders. Rewriting this derivative's documentation does not transfer ownership
of the original implementation, data, or assets.

[LICENSE](LICENSE) retains the original GNU GPL text. Individual source headers
and component notices govern exceptions; do not replace them with a blanket
repository license or remove them because the repository is private.

## Dependency and component inventory

| Component | Attribution / terms / role |
| --- | --- |
| Public PS5 payload SDK and its inherited platform fork | GPL-3.0-or-later according to the SDK/fork notices; native declarations and public platform layer |
| Mesa Vulkan runtime, NIR, ACO, PS5 Mesa-derived patches | Mesa MIT notices; source-specific copyrights retained |
| ps5-opengl shader-package writer | GPL-3.0-or-later; inherited through the public OpenGL SDK integration |
| LLVM/Clang/lld, libc++/libc++abi/libunwind, compiler builtins | Apache-2.0 WITH LLVM-exception and applicable component notices |
| zlib | Its original zlib license; static native build dependency |
| GoogleTest | BSD-3-Clause; host tests, not a PS5 runtime payload |
| bc7enc_rdo | MIT, Richard Geldreich; optional asset encoder |
| PacBrew ports | Each port retains its own license and redistribution conditions |
| UFS2Tool | BSD-2-Clause; optional filesystem-image tooling |
| MkPFS and Python dependencies | Their own upstream licenses; optional image tooling |
| Shared graphics broker | Copyright (C) 2026 Mihawk-99, LGPL-2.1-or-later; exception to inherited project GPL code |
| Windows Mesa/Zink DLLs | Mesa MIT; optional frontend, not the native inference driver |
| MinGW-w64 inputs | Their respective upstream terms; preserve notices with any distribution |
| llama.cpp / ggml qualification inputs | Upstream MIT notices; separate source/model provenance |

## Reproducible inherited dependency pins

These are the imported upstream tooling records, not a claim that every optional
component was used by the current qualification. Source scripts/manifests remain
the executable authority for their exact input set.

| Input | Retained revision or digest |
| --- | --- |
| Public SDK v0.42 archive | SHA256 `8cfbc7cd5811e719eb4f0c47eea668d3dc7b40bc8ab11c4a5031d40c23ec02da` |
| zlib 1.3.2 archive | SHA256 `bb329a0a2cd0274d05519d61c667c062e06990d72e125ee2dfa8de64f0119d16` |
| GoogleTest 1.17.0 archive | SHA256 `65fab701d9829d38cb77c14acdc431d2108bfdbf8979e40eb8ae567edf10b27c` |
| bc7enc_rdo | Revision `b9438627` |
| PacBrew image | Release `v0.40.2` |
| UFS2Tool | `b5307a60d5b4e3a68ba680e0e33cfadf05017c77` |
| MkPFS | `6cb8313dfe0c988ac52617794553f343243d3a56` |
| Broker extraction | PS5_Proton local revision `878c1e9` |
| Optional broker/Zink overlay | PS5_Mesa `f7ce91ac4c3697990bf89d79fdc61ae7cb98570b` |
| Imported native-release record | PS5_Mesa `47e9eb61ee7e1112194557e1e047178562827bc6`; no broker overlay or Zink |
| Optional WGL/Zink record | PS5_Mesa `b3588f78dd7fd46fbadc7ecd487e5f14d4213e4b` |
| Optional WGL toolchain | LLVM-MinGW `20260922-ucrt`, SHA256 `bb7bb7654b33d5aa8712acb837c963b2e0c56352560c76105270a3268c665c21` |

The original build integrates the public SDK fork pinned by its setup script
and the public PS5 OpenGL SDK's compiler tree. Fetched sources/tools stay under
ignored dependency directories; their presence does not license redistribution
without their original notices. The downstream's measured Mesa/SDK pins are
listed separately in the qualification report and UPSTREAM.md.

## Generated runtime and format tools

The inherited ELF converter, FSELF writer, and `tooling/native/libc_builder.cpp`
are independently authored GPL-3.0-or-later source. The generated companion
runtime consists of compatibility code and semantic loader metadata; it does
not contain a copied Sony runtime implementation. SharpProspero was a public
format reference, not a fetched, copied, or linked build dependency.

The source reproduction digest is
`e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036`.
The historical term "clean-room" is the original author's description; the
available evidence is the source/manifests and reproducible bytes, not an
independent audit of that development process. See [runtime/README.md](runtime/README.md).

## Presentation assets

The BlackBear icon, selection artwork, and `sce_sys/snd0.at9` selection track
are original BlackBearReloaded assets, Copyright (C) 2026 BlackBearReloaded,
distributed under GPL-3.0-or-later. The track is titled `Night Drive`. They are
not newly authored downstream inference assets.

## Distribution boundaries

No proprietary Sony SDK, extracted system-runtime implementation, encryption
key, game file, private credential, model weight, or raw private console capture
is newly distributed here. Optional native/static dependencies and Windows DLLs
have their own deployment obligations. Preserve their licenses when creating
any authorized distributable. See the [complete inherited notice](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/NOTICE.md)
for the immutable upstream wording and historical component context.
