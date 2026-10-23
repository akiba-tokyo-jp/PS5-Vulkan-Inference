# Q11: CPU queue lifetime and dependency contract

Control: `pc-next/a06-patch-forwardport-fixture` (`bdbc51d`). The executable
`pc_models/queue_contract.py` defines a deterministic software scheduler with
explicit tickets, ordered queues, cross-queue dependency coverage, visibility
handoffs, completion ownership, retained fault state, and a bounded wait.
This is a CPU reference model, not an asynchronous native queue implementation.
Native queue support is false, shader ABI is unknown, and hardware overlap is
unknown. In-place aliasing is rejected until a separate hazard contract exists.

Nine manual unit tests pass in normal and optimized Python, including 1,024
independent lifetimes. They verify serial and cross-queue reference outputs,
missing dependency/visibility rejection, no release before completion,
ambiguous submission retention without retry, unknown tickets, operation
failure, and alias rejection before ownership is acquired.

Run `python -B driver/mesa/test_pc_queue_contract.py`. No GPU, PS5, application,
network, persistent cache, or CI is involved. A native backend would additionally
need a public queue ABI, documented completion and visibility primitives,
audited memory ownership, and separately authorized hardware tests. Model
success is not evidence of hardware overlap or performance improvement.
