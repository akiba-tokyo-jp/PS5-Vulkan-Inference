# A06: pinned patch lifecycle

Status: implementation and host graph checks passed. Native qualification is
separate and prohibited for the current task.

`patch_lifecycle.json` records the exact Mesa pin, patch bytes, prerequisite
order, incompatible alternative patches, immutable control, offline status and
native status. `patch_plan.py` rejects unknown files, changed bytes, cycles,
duplicates, missing/reordered prerequisites and combined/standalone compiler
patch conflicts. A newly developed patch needs its own reviewed entry; the
registry never downloads or silently updates upstream source.

Four host test methods cover the valid control and runtime chain and the
rejection paths, normally and under `python -O`. Actual cumulative source
application and cross-compilation remain required in addition to the registry:
a valid dependency graph does not prove C code compiles or GPU behavior works.

The registry retains the historical bounded status of existing snapshot,
compiler and idle mechanisms. It does not promote the new platform changes to
native acceptance. Restoring the exact old patch list and original archive is
the rollback. No history is rewritten and no CI is invoked.
