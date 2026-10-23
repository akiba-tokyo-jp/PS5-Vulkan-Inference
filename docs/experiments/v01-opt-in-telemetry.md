# V01: opt-in structured submit telemetry

Status: implemented with actual-source PC fixtures; native measurements pending.
Control: Q09 runtime policy plus M05 checked command counts. The patch touches only existing observer blocks and
observer clock reads, preserving submit/wait/completion behavior.

Ordinary builds now compile out the existing ten-second submission observer,
its CPU clock reads and native timing-counter updates. No environment check,
counter update or formatting is added to the disabled hot path. Explicit
`RADV_PS5_EXPERIMENT_TELEMETRY=1` builds emit aggregate JSON windows under the
existing process submit lock. Fields include command words, submissions, claim,
copy, flush, AGC and suspend CPU time. Addresses, tensors and model identifiers
are omitted. Unsupported GPU busy and memory-bandwidth counters are null.

The CPU fixture extracts and compiles the actual observer in both modes. The
disabled arm makes zero observer clock calls and emits no output. The enabled
arm checks a deterministic two-submission aggregate and unsupported null fields.
The numbers in this fixture are artificial CPU stub values, not GPU timings.

Telemetry must be disabled for performance cohorts and enabled in a separate
diagnostic cohort. Allocation, cache-line, lock-hold and compiler-resource
extensions must retain the same opt-in rule; this patch does not pretend that
unsupported hardware utilization counters have become available. Keep ordinary
error reporting independent. Rollback is the exact no-observer control archive;
no measured inference speedup is claimed from removing observer work.

Both affected PS5 translation units also cross-compile on the PC with the
telemetry define enabled; the cumulative default arm compiles without it.
