# A01 follow-up: verification that scales with each compilation unit

Control: `3f9cf0b`. Branch: `pc-next/a01-unit-dependency-verification`.

The full-archive attempt exposed repeated hashing of the entire archive's
dependency union around every compiler invocation. Verification work therefore
grew as the product of translation-unit count and whole-build input count.
That partial attempt was deliberately stopped through the existing input-drift
gate before adopting this source change; it is retained as incomplete.

The builder keeps complete dependency content checks at global build and
publication boundaries. Each compiler invocation additionally verifies its own
declared dependencies, pinned overlay copies and patched files before and after
compilation. The actual compiler dependency file is checked against captured
inputs. A previously unseen unit dependency forces another stabilization pass,
even if that file was already known to another unit. New source overlays are
tracked when copied instead of walking the entire source tree for every unit.

Seven manual checks pass normally and under `python -O`. They cover a changed
current input, a changed future-unit input, a changed unrelated input caught by
the global boundary, missing/uncaptured inputs, overlay/new-patch coverage and
fresh-dependency drift. An instrumented three-file unit hashes three files from
a twenty-file global set. This is a host verification work count, not GPU time.

Full archive preparation is recorded separately. Native execution, console
connection, application relink and CI are prohibited; persistence remains off.
Rollback selects the control verification strategy. No dependency is permitted
to bypass the final whole-build content check.
