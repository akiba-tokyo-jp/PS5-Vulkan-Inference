# Q11 follow-up: Bounded dependency traversal

Control: `pc-next/v03-stub-linked-corpus` (`364a422`). The CPU-only queue model
now caps work admission and wait steps at 4,096 and traverses dependency graphs
iteratively with a visited set. This prevents recursive-stack failure or
repeated traversal of shared ancestors. Exhaustion rejects new work before
ownership transfer. This does not modify native queues or claim hardware
asynchrony.

All 11 queue tests pass in normal and optimized Python. Additional cases cover
1,500 dependency links with both positive and absent-ticket queries, exhausted
work admission with untouched output ownership, and invalid wait budgets.
The previous 1,024 independent lifecycle cases remain included. Native ABI,
visibility, completion, and hardware overlap gates remain unchanged and pending.
No PS5, GPU, application, network, cache activation, or CI was used.
