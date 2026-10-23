# V03: bind public host symbol-tool and packager inputs

The public development-profile and standalone preparation paths now capture the
selected NM executable and its transitive local PE imports before symbol
inspection. The standalone wrapper also captures the native packager's local
imports. This closes a preparation-provenance gap; no driver patch, compiler
policy, application code, SDK or generated driver is changed.

The control is `f8a8c2a8fd76b9879052812320141f6573d36b39`. The independent branch
is `pc-next/v03-symbol-tool-closure`, with code commit
`70a26c4261e618a70e315a142b91fb94b39b43d7`. The
[machine-readable result](pc-next-v03-symbol-tool-closure.json) records exact
source hashes, checks and boundaries.

`host_tool_closure.py` uses the existing PE parser with a separate proof schema.
It records the executable, recursively consumed local DLLs, and each declared
DLL directory's complete immediate file inventory, including an empty set.
The executable's own directory is always included. Missing non-system imports,
non-PE images, escaping DLL paths, changed DLL contents and adjacent DLL
insertion fail closed. Tool, inspected archive and search-directory aliases are
resolved before constructing the invocation; the consumed arguments use those
same canonical paths. NM has a fixed canonical working directory and bounded
PATH, and its inputs are checked immediately before and after each invocation.
The development-profile builder uses this shared invocation and the existing
Python archive parser for its final adapter-body comparison, removing an outer
unbound archiver call.

For standalone packaging, the wrapper inventories the canonical MSYS DLL
directory, compiler-tool directory and native packager directory before invoking
the child builder. Its working directory is the captured MSYS DLL directory.
The optional `HostDllRoot` PowerShell parameter binds that same canonical
directory at the front of the child's PATH; omitting the parameter retains the
previous manual caller's workspace-derived default. All host file/directory
arguments in the maintained wrapper's fixed command are absolute. Remaining
builder paths derive from those inputs, its absolute script directory or the
compiler's resource-directory query; this change does not alter compilation
database working-directory semantics. The outer snapshot checks enclose the
whole PowerShell child, including its nested NM and packager calls, and repeat
at publication. No native packager or compiler was invoked for this correction.

Focused tests passed **39 normally and 39 with `python -O`, with zero skips**.
The real Windows junction fixture retargets only task-owned temporary aliases
and verifies that the invoked executable, inspected input, CWD and PATH remain
the previously captured canonical locations. Other fixtures mutate NM and both
levels of imported DLLs before and after a mocked call, insert a DLL into an
initially empty executable directory, change the builder CWD after capture,
reject invocation-context overrides, and prevent published output on drift or
tool failure. Production development-profile symbol handling and standalone
profile admission both run through the maintained helper. Command tests retain
the local-only mode restrictions and check every host path argument.

The actual modified PowerShell script parsed with **zero AST errors** and has
the optional parameter. Read-only inspection of the installed tools captured
**four NM PE images and three packager PE images**, including the empty native
packager-adjacent DLL namespace. The unchanged compiler package identity before
and after the separate host-tool capture was
`ed242ea1aab0fa7d9fcc935e8f1782693f4bba81e84331977d91d41bed922455`.
`capture_compilers` and `capture_package`, their source bytes, schemas and
semantic identity rules are unchanged.

To repeat the focused tests from the repository root, select a Python executable
and permit task-owned Windows junction creation in the local execution sandbox:

```powershell
$python = '<python-executable>'
Push-Location 'driver/mesa'
& "$python" -m unittest test_host_tool_closure test_standalone_artifact test_development_profile test_toolchain_closure
& "$python" -O -m unittest test_host_tool_closure test_standalone_artifact test_development_profile test_toolchain_closure
Pop-Location
```

This is a bounded local static-import and invocation proof. Windows system DLLs
remain explicitly unhashed; OS loader state and arbitrary runtime-loaded
plugins are unqualified. It is not an OS-wide hermeticity or GPU qualification
claim. Existing profile/build/artifact receipts retain their original validator
revision and initial DLL-proof limitations; this correction does not establish
before-use evidence retrospectively. The integration owner may separately
revalidate existing artifact bytes with bound diagnostic tools. No 704-object
build, profile build, compile, link, packaging, PS5 access, native driver/GPU
execution, network, deployment or CI was performed for this correction.
