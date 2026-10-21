# PS5 completion snapshot race

Qualification expanded the deterministic concurrent-poll checks before running
the console stress test. The original PS5 Mesa poll and the initial idle-marker
candidate both reconstruct a low-32-bit marker against a submitted snapshot
that another CPU thread can make obsolete.

For example, submitted=10 is sampled, then another submission publishes 11 and
the GPU completes 11 before the marker read. Reconstruction against 10 can
produce completed=18446744069414584331. That is false completion, not elapsed
time or a real GPU address. The initial speed result did not test this schedule.

The standalone host model reproduces false completion in 5 of 24 injected
interleavings, including sequence wrap boundaries. The fix rechecks submitted
after reading the marker and conservatively returns cached completion if the
snapshot changed. All 24 fixed cases defer correctly and make progress on the
next poll, without inventing completion. No marker packets, GPU barriers,
timeouts or buffer lifetime rules change.

This is a separate correctness branch. Qualification must use the fixed code
as its common baseline and compare the idle fast path on/off against it.
Previous timing samples remain historical; they are not pooled with this new
baseline. The unqualified initial idle candidate must not be adopted merely
because its completed-fence hot loop was faster.

Manual reproduction uses `driver/mesa/check_completion_snapshot.py` and the
actual source functions. The fixed archive differs in one of 704 ELF members.
At this commit host regression and PS5 cross-compilation pass; console stress
and application qualification are separate gates, not inferred from this test.
No CI is used.
