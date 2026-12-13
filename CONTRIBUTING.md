# Contributing to the downstream driver work

Contributions here target the inference-oriented derivative of
[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). Credit original work using
[UPSTREAM.md](UPSTREAM.md); upstream graphics fixes and their measured results
must remain attributed to their authors.

## Change scope

For a driver experiment, describe the exact shared mechanism, common pinned
control, one changed factor, expected clients, and fallback. Keep application
math or model changes separate. For documentation, preserve numerical records
and make the current branch/source availability explicit.

Write new prose, comments, commit messages, and PR descriptions in English.
Preserve technical identifiers and legal notices. Document prerequisites and
unknowns instead of assuming a PC AMD stack works on a PS5.

## Verification

Choose manual checks that exercise the changed behavior. Driver code needs
appropriate build/static checks and bounded native evidence before any hardware
claim. Documentation needs working relative links, English prose, correct
provenance, unchanged evidence, and consistent branch references.

CI is prohibited: do not use GitHub Actions, workflow dispatch, other CI, or
`make ci`. Inherited automation files do not authorize running them. Local
commands should be explicit and scoped; a successful host test is not a
console or model-quality result.

Numerical acceptance thresholds must be declared before measurement. Record
all failures, warmups, cache conditions, launch counts, and tail samples.
Retain a default-off switch for unaccepted behavior. See
[the experiment guide](docs/experiments/README.md).

## Files and licensing

Never commit private connection details, raw logs/prompts/images, model weights,
credentials or their hashes, extracted system modules, or generated runtime
binaries. Keep `.local/`, `.deps/`, `build/`, and `dist/` ignored. Review staged
files carefully before pushing to this public repository.

Keep existing copyright holders and SPDX identifiers. The repository's GPL
notices do not replace MIT, LGPL, Apache, BSD, or other component terms. See
[NOTICE.md](NOTICE.md). A source pin and license review are required before
importing additional code. No nonpublic Sony SDK is a permitted dependency.

Changes to loader/ELF/runtime tooling need a focused deterministic format check;
loader-visible compatibility claims also require authorized console evidence.
Preserve source, SDK, archive, SELF, shader, and fixture provenance for every
published result.
