# Q04: immutable per-call submission plans

Status: implemented and PC checked; not qualified on PS5. The control is Q09
plus M05 checked-size arithmetic. Select `0009-ps5-immutable-submission-plans.patch`
after those patches; no profile is activated automatically.

The candidate constructs stream pieces, split units and AGC part offsets before
taking the process queue lock. The resulting metadata is immutable for the call;
it retains no pointer across reset or a future submission. Vulkan's existing
external synchronization of recorded command buffers remains required.

Up to 64 raw pieces use bounded stack metadata and require no heap allocation.
Larger submissions reserve all three arrays outside the queue lock, check every
reservation, and release private metadata after unlocking. Sequence assignment,
ring claim, command copying, completion placement and AGC submission stay ordered
inside the lock. Required preambles are repeated at the same split positions.
Known oversized plans fail before claiming queue memory or latching a submit
fault. Empty submissions retain the previous sequence semantics.

Manual CPU validation compared the actual planning functions with a reference
planner for 50,000 deterministic stream/chunk/split/postamble cases. Seven
boundary and allocation-failure cases passed, including exact AGC room, one word
over, failed stream status, three reservation failures and larger metadata.
Small plans made zero metadata heap allocations. The fixture also checks that
planning precedes the queue lock and no metadata append remains inside it.

The five affected winsys translation units cross-compiled on PC with the pinned
release PS5 command database, captured selection closure and fresh compiler
dependency inventory. Unselected archive members were preserved. Archive SHA-256:
`e6584fa607cc6de3f0d28738cb55499996043e08f1ea30a8753399f128652d7b`.
Private evidence: `.local/q04-host-plan-003` and `.local/q04-native-compile-001`.
CPU fixtures use allocator stubs and do not establish GPU behavior or speed.

Later authorized standalone checks must compare exact emitted command bytes,
split/preamble/completion offsets, concurrent submitting contexts, reset/secondary
lifetimes, host lock time and allocation counts. Accept only with equivalent
outputs and bounded memory, useful host savings, and no quality/stability
regression. Roll back this patch independently to the control planner. No PS5
connection, application relink, cache persistence or CI was performed.
