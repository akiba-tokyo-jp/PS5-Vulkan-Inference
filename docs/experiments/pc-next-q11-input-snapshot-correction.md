# Q11 mandatory correction: Submission input ownership

Control: `pc-next/x05-stable-norm-correction` (`1b2884c`). Independent review
found that `Work.inputs` retained the caller's mutable list. Replacing its
entries after submission could read an unowned/released buffer and leave the
original buffer's ownership ticket uncleared. Earlier 9/11-test records are
preserved but do not qualify this case without the correction.

Submission now snapshots an immutable input tuple before acquiring resource
ownership. Execution, completion, failure retention, and model teardown all
use that same inventory. Twelve tests pass in normal and optimized Python.
The new test replaces, clears, and appends to the original caller list after
acceptance, including a released replacement buffer. It verifies original
data use, no early release, no leaked original ticket, and no ownership/read
of the released replacement. This follow-up is required for Q11 CPU admission.
No native queue/backend claim, PS5, GPU, network, application, or CI is involved.
