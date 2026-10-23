# X06 mandatory correction: Validate before hashing

Control: `pc-next/q11-input-ownership-snapshot` (`627fc69`). Independent review
found that hashing/JSON serialization preceded bounded row/scalar checks.
A deeply nested scalar could raise `RecursionError` before the failure latch;
oversized rows could be serialized before admission. The earlier six-test
record remains historical and is insufficient without this correction.

Admission now checks exact primitive fields, task identity, bounded digest,
row count/width, finite float or bounded integer scalars, and creates a bounded
owned snapshot before any hash/serialization. Only that snapshot is hashed and
retained. Malformed-input failures latch the job and block publication. The
CPU model bounds integers to 63 magnitude bits; it is not a general tensor
transport or native protocol implementation.

Eight tests pass in normal and optimized Python. New cases include a 3,000-deep
nested scalar, 100,000-entry rows/outer inventories/digests, oversized integers,
nonfinite/custom scalars, a hashing sentinel proving invalid inputs never reach
serialization, and caller/returned nested-list mutation after admission.
No native/network/GPU execution, PS5, application, persistent cache, or CI is
involved. This follow-up is mandatory for X06 CPU admission.
