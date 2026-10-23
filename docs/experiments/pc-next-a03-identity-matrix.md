# A03 PC follow-on: actual compiler path/flag/header matrix

The executable fixture compiles and runs a CPU-only C reference under five
conditions: baseline, a relocated path with spaces and Japanese characters,
changed optimization, changed define and changed header. Equivalent relocation
must produce the same canonical input identity and byte-identical object.
Flags, defines and headers must produce distinct identities; all CPU outputs
must match an independent bounded integer oracle. No GPU library is linked.
All five cases passed. The fixture explicitly disables incremental-linker COFF
timestamps with `-mno-incremental-linker-compatible`; the earlier uncontrolled
COFF trial differed only in its timestamp byte and is preserved privately.

This is an actual Windows PC compiler matrix, not a claim that Linux/other SDK
environments were tested. Compiler/environment rejection and source snapshots
remain separate guards. All outputs and exact identities stay in the private
result manifest. No PS5 connection, native title, application relink or CI is used.
