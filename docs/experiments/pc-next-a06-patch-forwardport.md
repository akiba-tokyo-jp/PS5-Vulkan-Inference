# A06: Executable patch maintenance fixture

Control: `pc-next/a03-toolchain-closure` (`eb8215c`). Run manually:

```
python -B driver/mesa/check_pc_patch_lifecycle.py --clang <absolute-host-clang> --out .local/<fresh-output>
```

The fixture creates an isolated local Git repository without remotes, disables
hooks and automatic line conversion, and generates full-index patches. It
exercises exact application, an independent upstream annotation with a clean
three-way forward port, an actual semantic conflict with an unmerged index,
and an explicitly regenerated patch after that conflict. Three separately
compiled and executed host CPU oracles verify the resulting behavior.

The patch lifecycle validator separately rejects a missing prerequisite, wrong
Mesa pin, dependency cycle, and modified patch digest. Registry dependencies
are synthetic validator inputs; they do not claim that two alternative source
patches should both be applied to a real Mesa tree.

Result: 4 Git cases, 3 host compile/link/execute oracles, and 4 invalid lifecycle
plans passed in normal and optimized Python. Evidence is private under
`.local/a06pc2` and `.local/a06pc3`. An earlier line-conversion fixture failure
is retained in private staging; the final fixture explicitly uses LF bytes.
No native driver, PS5, network, CI, or application executable was used.

Success permits mechanical patch-maintenance testing only. A changed Mesa pin
still needs source review, fresh dependency closure, full cross-compilation,
and separately authorized native qualification. A conflict stops publication;
there is no automatic semantic conflict resolution or deployment.
