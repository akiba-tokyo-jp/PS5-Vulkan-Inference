# A01: align ELF bodies before indexing replacement archives

`build_members.replace_occurrences` now pads each stored BSD extended name with
NUL bytes so the following ELF body begins at an eight-byte archive file offset.
The stored name length includes that padding, as the existing parser expects.
The padding is calculated from the current file offset plus the 60-byte member
header and encoded UTF-8 name, so previous member sizes also affect it. Member
names, order, occurrence identity and ELF bytes remain unchanged.

The first indexing call explicitly selects `llvm-ar --format=gnu s`. The
unpadded control failed real LLVM indexing with `Insufficient alignment` for
the four odd name-length residues. Padding alone removed that failure, but
LLVM's default BSD output introduced an `__.SYMDEF` index that the maintained
parser does not accept. Selecting GNU format on the freshly emitted, unindexed
archive produces its supported ordinary archive, GNU symbol index and long-name
table. Requesting GNU format after a BSD index already exists does not establish
that conversion; recovery must use the corrected writer before its first index.
The parser is unchanged.

The independent branch is `pc-next/a01-archive-body-alignment`, with control
`f8a8c2a8fd76b9879052812320141f6573d36b39`. The
[machine-readable result](pc-a01-archive-body-alignment.json) records exact
source hashes and actual results. The separate V03 symbol-tool branch remains
at its preserved commit and is not part of this correction.

Four new unit fixtures cover all 64 combinations of name/body length residues,
duplicate occurrence replacement, unchanged control bytes, names and order,
UTF-8 encoded-name lengths, ordinary archive magic and an empty archive. The
focused archive/build/coordinator/shard suite passed **61 tests normally and
61 with `python -O`**, without skips. Unit archiver calls are mocked; the actual
LLVM gate below supplies the executable-format evidence.

`check_archive_alignment.py` compiles three inert ELF64 x86_64 relocatable
fixtures with the installed Clang and never executes them. Its eight cases use
long names spanning every residue modulo eight, two occurrences of each name,
different trailing-body lengths and a replacement of only the second occurrence.
It exercises the maintained writer and actual LLVM indexer, `llvm-ar t` and
`llvm-nm --print-armap --defined-only --extern-only`. It checks eight-byte ELF
offsets before indexing, then exact indexed bodies/order/duplicates, GNU index
and long-name table, and the expected replacement symbols afterward. Tool
executables, compiler package, adjacent DLL inventories, generated sources and
ELF inputs are bound by hashes checked around the actual calls. Canonical tool
paths, their controlled working directories and an explicit tool-directory PATH
are used. Windows system DLLs and arbitrary runtime-loaded plugins remain
unqualified.

The actual checker passed in both normal and optimized modes: each run reproduced
**four legacy alignment failures**, then passed **all eight corrected indexing,
archive-list and NM symbol checks**, verifying **16 duplicate member occurrences**
from **three compiled inert ELF fixtures**. Both runs used the exact same corrected
writer bytes recorded in the machine-readable result.

From the repository root, use fresh output names and explicit local executables:

```powershell
$python = '<python-executable>'
$clang = '<clang-executable>'
$llvmAr = '<llvm-ar-executable>'
$llvmNm = '<llvm-nm-executable>'
& "$python" 'driver/mesa/check_archive_alignment.py' --clang "$clang" --llvm-ar "$llvmAr" --llvm-nm "$llvmNm" --out '.local/archive-alignment-new-run'
& "$python" -O 'driver/mesa/check_archive_alignment.py' --clang "$clang" --llvm-ar "$llvmAr" --llvm-nm "$llvmNm" --out '.local/archive-alignment-new-run-O'
Push-Location 'driver/mesa'
& "$python" -m unittest test_archive_alignment test_build_plan test_archive_layout test_complete_archive test_object_shards
& "$python" -O -m unittest test_archive_alignment test_build_plan test_archive_layout test_complete_archive test_object_shards
Pop-Location
```

The previous 704-unit run compiled its objects successfully and then failed
indexing the aggregate archive. Those original results and sealed shards remain
separate evidence. This correction's small fixtures do not claim that full
archive recovery has completed; the integration owner verifies that separately
from all sealed objects. No original archive, sealed shard, root worktree,
shared SDK or toolchain is modified here. No PS5 access, target ELF/driver/GPU
execution, application change, network, publication, deployment or CI occurs.
