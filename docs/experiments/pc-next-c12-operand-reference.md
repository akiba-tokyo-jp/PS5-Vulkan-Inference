# C12 follow-up: exact operand matrix and limited CPU references

Branch `pc-next/c12-operand-reference-matrix` stacks on `ae56742`.
32 exact instruction/operand forms cover gfx1013/gfx1030: the earlier twelve
forms plus scalar/inline/literal operands, neg/abs, half-selection and clamp
variants. Three installed tool entry points produce 192 requests. MSYS LLVM MC
and MSYS Clang's integrated assembler each accept and disassemble 41/64 forms
(82 total). The installed llvm-mingw Clang rejects all 64 requests because its
build lacks the AMDGPU target triple. Those failures are toolchain availability
evidence, not 64 unsupported-instruction findings. LLVM MC's exact bytes and
Clang's object/disassembly identities remain distinct evidence. The initially
requested second `llvm-mc.exe` was absent; that setup failure is retained privately.

Separate CPU reference work crosschecks all 65,536 F16 encodings using an
independent integer/exponent decoder against Python's binary16 conversion, and
524,288 packed signed/unsigned dot cases using byte-decoder versus signed-byte
interpretation algorithms, including modular U32 accumulation boundaries.
4,096 sequential F16-widen/F32-product/F32-add references are prepared. This
explicit reference order is not asserted to equal an unsupported GPU dot's
rounding semantics. NaN payloads are not claimed. A limited 64-case future
numeric fixture is recorded as data; it contains no executable GPU program and
requires fresh owner authorization before any later console work.

No host acceptance establishes PS5 support, correct hazards, native denorm/NaN
behavior or performance. Host rejection may be syntax, operand form or target
availability. The upstream unsigned-dot negative observation remains retained;
integer dots, BF16/FP8, MFMA and WMMA remain excluded. No capability/default or
compiler precision contract changes.

Reproduce `check_opcode_operands.py` with explicit assembler/disassembler paths
and `check_instruction_references.py` with fresh output directories. Accepted
private outputs and exact counts are in the JSON companions. No PS5, native
execution, driver loading, network, application changes, CI or cache enablement.

A separate `pc-next/c12-matrix-provenance` follow-up, controlled against `f9714bd`, reran all 192 requests with the same 82 accepted/disassembled forms. It records three version lines and substitutes `<host-object>` for private object paths in disassembly. This changes tool-result provenance only; no instruction, capability or runtime source changed. The reproducible artifact is `.local/pc-c12-reproducible-matrix`.
