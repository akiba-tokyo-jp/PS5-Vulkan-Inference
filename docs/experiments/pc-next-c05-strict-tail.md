# C05 follow-up: declared backing and strict page-end tails

Branch `pc-next/c05-strict-tail-boundaries` stacks on `0d8473c`.
The maintained oracle checks the address and width of every selected NIR access
before and after vectorization against explicit fixture backing capacity; equal
returned values alone are insufficient. The ordinary corpus has 256-byte backing.
Its sole padded case is three readonly global 16-bit loads, start byte 1,
alignment 1, constant base, normal access. The existing AMD/NIR callback allows
the extra read bytes and all remain inside that declared backing. This is not
permission to overread an arbitrary application's allocation.

945 additional no-padding cases place the final requested byte at byte 4095
of a declared 4096-byte backing/page-end window. They cover all seven modes,
five alignments, 8/16/32-bit values, 2/3/4-element tails and normal/volatile/barrier
conditions. Each post-vectorization NIR access stays within backing, and the
strict load byte set is exactly identical: no additional bytes are accepted.
Stores always require exact byte sets and values. Actual float/int returned
component bits remain compared by the graph oracle. Existing per-component
bounds-check and robust mode inputs are retained; the fixture does not implement
native bounds-check hardware, page tables or complete Vulkan robustness lowering.

Combined accepted outcome: 2,835 actual NIR shapes, 22,680 sampled access/value
checks, 422 merged shapes, 2,413 retained, one explicitly attributed padded read,
and all 945 strict tails without padding. No runtime patch, safety weakening,
buffer-size inference or performance claim is introduced.

Accepted output `.local/pc-c05-strict-tail-1`; reproduce `check_memory_modes.py`.
Earlier evidence/attempts remain preserved. Physical memory transaction width,
native mapping boundaries and hardware conformance remain separate. No PS5,
native execution, network, application changes, CI or cache enablement.
