# A02 PC follow-on: transaction failure edges

Control: `197d11e11c34ccb47d018455af71cdabd6c7c57f`.
The directory and single-file publication helpers now preserve private failure
evidence for interruption, preparation failure, destination races and failed
rename. Best-effort failure metadata cannot replace the original exception.
Single-file failures receive a private sidecar; no partial artifact is published
or deleted. Explicit output symlinks are rejected before path resolution.

Eleven CPU tests pass normally and under `python -O`, including actual context
exit under a denied-rename stub and a denied-metadata-write stub, interruption,
missing output, successful file publication and another owner's destination.
These are local filesystem tests, not console behavior or performance evidence.
No CI, driver activation, PS5 access or persistent-cache activation occurred.
