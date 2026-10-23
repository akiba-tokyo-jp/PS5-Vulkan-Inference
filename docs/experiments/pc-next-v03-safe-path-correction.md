# V03/A02 mandatory correction: Corpus artifact paths

Control: `pc-next/x06-bounded-message-admission` (`726ff9a`). Independent review
found that custom corpus IDs were checked only for uniqueness and could escape
atomic staging through traversal or absolute paths. The initial V03 record is
preserved but is insufficient for custom corpus admission without this fix.

All IDs and shader names must now be one portable ASCII component of at most
64 characters, with safe characters, no rooted/drive/UNC syntax, trailing dot/
space, or Windows reserved device basename. All cases and resolved output
destinations are validated before output creation, compiler invocation, or
data generation. Each case destination is resolved and checked again before
creation. The shared quality validator uses the same component predicate.

Four tests pass in normal and optimized Python. They preserve the existing
13 IDs, reject traversal/absolute/drive/UNC/reserved/malformed names, assert no
compiler or data generation and no partial output for invalid custom IDs,
and model an escaping resolved destination without requiring symlink privileges.
No filesystem writes outside the test workspace are attempted. This follow-up
is mandatory for V03 custom corpus/A02 artifact admission. No PS5, GPU, network,
application change, persistent-cache activation, or CI is involved.
