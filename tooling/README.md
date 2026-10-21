# Inherited native build tools

This English guide belongs to the unofficial inference-driver derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Its original authorship
and license chain are recorded in [UPSTREAM.md](../UPSTREAM.md).

The native format tools are C/C++; Make and Bash coordinate their invocation.
The inherited application build compiles target code and CRT, links a PIE with
public SDK imports/static archives, converts the accepted PS5 ELF layout, wraps
a deterministic development SELF, and assembles the selected title/package.

## Boundaries

Keep constructors, imports, TLS/unwind information, RELRO/segment alignment,
and loader metadata explicit. A deterministic artifact does not prove that
every loader or console revision accepts it. Source and runtime compatibility
tests have their own evidence.

The runtime generator reads versioned manifests and emits the companion module
described in [runtime/README.md](../runtime/README.md). Dependency bootstrap uses
ignored local caches; optional asset or filesystem-image tools retain separate
licenses. No proprietary SDK/runtime binary is a supplied dependency.

The downstream Windows inference recipes are explicit cross-build/link helpers
on the qualification branch. They are separate from the inherited Linux
Make/Bash environment. All checks are manual; no CI or `make ci` is allowed.

See [native tooling](../docs/NATIVE_TOOLING.md), [NOTICES](../NOTICE.md), and
the [original tooling page](https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/tooling/README.md).
