# CPU checks of the exact composed source, 2026-10-23

All 19 maintained checker groups passed against the second-stage source from
`offline-integrated-vector-h3-001`, prepared at source revision `0b98b38`.
The source snapshot contains 223 files. Its canonical tree SHA-256 is
`1a50ebda03cb5c1269801b316dd4887d5ad0d00514c320f10a06dbbc64ec32b3`:
SHA-256 of compact, key-sorted JSON mapping relative file paths to raw-byte
SHA-256 hashes. The complete private manifest is
`.local/combined-cpu-checks/source-manifest.private.json`; the
[selected record](combined-source-cpu-checks-20261023.json) includes inspected
source hashes, fixture/checker hashes, exact results and artifact directories.
The source hashes were rechecked unchanged after execution.

| Checker | Passing scope |
| --- | --- |
| Sync predicates and real conditions | 10 actual-function cases; 2 real host condition cases; busy scan uses 2 polls, host-ready scan uses 0 |
| Queue wait policy | 8 cases, bounded requested sleeps and progress resets |
| Platform initialization | Futex off/on x observer off/on: 13, 13, 12, 12 cases |
| Shared queue fault | 80,000 concurrent fault calls; one first-fault notification; 4 retained and 4 normal BO classes; 2 ring/callback cases |
| Shared state setup | 9 transactional publication/failure cases |
| Submission planning | 50,000 reference cases; 7 boundary/allocation-failure cases |
| Command chunk reuse | 10,000 record/reset cycles; 25 additional lifecycle cases; zero warm heap allocations |
| Queue storage | 50,000 ownership cases; 10,000 dedicated reuse cycles; zero warm Direct allocations |
| Sequence admission and marker reconstruction | 500,000 reference cases each; 10 wrap/race/stale/rejection cases |
| Memory sizes | 200,000 alignment-property cases; 21 boundaries |
| Checked cleanup | 32 scenarios; 4 retained retry checks; 6 allocation rollback scenarios |
| Mapping ownership | 19 scenarios |
| APU heap budget | 20,000 layouts |
| Granule allocator | 512,357 operations; 1,022 exhaustive maps; 44,688 boundaries; 240,000 random steps; all 8 probe comparisons |
| Adapter ABI 3 | 15 validator cases, including checked-cleanup contract members |
| Clock helper | 8 cases, including valid zero and ambiguous-storage retention |
| Submit telemetry | Enabled/disabled modes pass; disabled observer calls the clock zero times |
| Completion snapshot | 24 schedules per arm; original has 5 false completions, composed source has 0 and later progresses in all 24 |
| Idle polling | Both controls pass 10,000 hot idle polls plus pending, completion, concurrent-submit and wrap checks |

Granule checks directly extract the composed candidate and compare it against
the pinned Mesa platform source. Exact raw control/candidate hash arguments are
required in that mode. A wrong candidate hash is rejected before an output
directory is created. Total bitmap probes were 46,317,800 reference and
1,337,239 candidate. These are instrumented source bitmap accesses, including
marking, not allocation timings or a runtime speedup. The pinned control's CRLF
bytes differ from its Git blob bytes; normalization matches the declared pin
and both raw/blob hashes are retained.

Three checkers were adapted; runtime source was untouched:

- `check_platform_init.py` now extracts only the actual callback declarations
  and setter, so M02's neighboring cleanup state is not accidentally included.
  It includes V01's complete observer conditional and tests all four futex /
  observer combinations. The test clock stub may be unused when observers are off.
- `check_queue_fault.py` supplies M02's checked-cleanup success adapters and
  memory metadata, plus Q06's reusable-storage field. Its existing release case
  now uses an oversized dedicated allocation so it still exercises release.
  Eligible reuse is exercised by the separate storage checker; cleanup failures
  remain exercised by the separate cleanup checker. The actual extracted fault,
  callback, retire and BO-destroy function bodies are unchanged.
- `check_granule_allocator.py` accepts an explicitly hash-pinned composed
  candidate without applying its standalone patch again. It retains the old
  patch-copy mode and rechecks unchanged source inputs after execution.

The initial initialization/fault fixture compilation errors and the subsequent
memory-field initializer error remain in the private artifact directory. They
were test extraction/stub mismatches, not observed runtime defects. Passing
attempts are explicitly identified in the selected record.

These checks execute extracted implementation functions with controlled service
stubs; real host conditions and the fault fixture use host threading. They do
not establish PS5 kernel/AGC behavior, physical memory visibility, Vulkan
conformance, native timing or model quality. This verification performed no
full crossbuild, driver-library loading, application relink/deployment, console
connection, network access or CI. Persistent caches remain disabled. Earlier
native failures, exclusions and unqualified intervals remain unchanged.
