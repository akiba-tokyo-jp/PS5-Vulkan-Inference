# A01 review follow-up: system-header dependency coverage

Control: `b1f9aa0`. Branch: `pc-next/a01-system-header-dependencies`.

Independent review found that an admitted compile database could use `-MMD`
with an existing `-MF` output. That combination omits system/SDK headers from
fresh dependency files even when the resulting inventory is nonempty. The
complete-build database currently uses `-MD` in all 714 commands, so this gap
does not invalidate its separately running 704-member preparation.

Every selected command is now normalized to exactly one `-MD -MF` output.
Incomplete `-MMD`, phony-rule `-MP`, and old joined/separate output flags are
replaced. Dependency-only/frontend overrides and forwarded preprocessor
dependency flags fail closed. Target, optimization, include and Make-target
flags remain present in the actual recorded compiler command.

Five manual unit checks passed normally and under `python -O`. A real installed
Clang compiled a PC-only consumer twice against a synthetic `-isystem` SDK
header: the control `-MMD` file omitted that header, the normalized `-MD` file
contained both source and header, and changing the header was rejected by the
dependency snapshot. No program was linked or executed in this regression.

Reproduce with `check_system_header_dependencies.py --clang <host-capable-clang>
--out <fresh-private-directory>`. Private commands and results are in
`.local/sdk-deps-001`. New combined profile builds use this normalization;
historical artifacts and their measurements remain untouched. No PS5
connection, native execution, application change, persistent cache enablement
or CI occurred.
