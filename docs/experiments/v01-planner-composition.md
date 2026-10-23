# V01 composition with immutable submission plans

`0015-ps5-integrated-submit-telemetry.patch` adapts V01's observer guards to the
Q04/Q12 submission-plan contexts. Use it instead of the independent V01 patch
`0012-ps5-opt-in-submit-telemetry.patch`; do not select both.

The default still removes observer clock reads, counter updates and formatting.
The explicit diagnostic define remains `RADV_PS5_EXPERIMENT_TELEMETRY=1`.
Required clocks for deadlines, completion and timestamp semantics are preserved.
The change does not add sampling, dispatch batching or cache-action removal.

The extracted actual observer block passed enabled and disabled CPU fixtures.
The disabled build made zero observer clock calls and emitted no output; enabled
output retained structured fields and unknown GPU metrics as null. Private
evidence: `.local/integrated-telemetry-host-002`. Full composed release checks
are recorded by the integration report. This is observer behavior on PC, not a
native performance result. Roll back by omitting this selectable delta. PS5
access, application relink, persistence and CI were not performed.
