# A03 PC follow-on: explicit compiler environment guard

Control: A02 transaction follow-on over `197d11e`.
The existing `ControlInputSnapshot` automatically rejects nonempty compiler
override/header-search variables before preparation and at every subsequent
verification. This covers fifteen named controls including CPATH, CL,
CCC_OVERRIDE_OPTIONS, SDKROOT and SOURCE_DATE_EPOCH. No values are printed or
recorded. Unrelated environment variables are neither enumerated nor read.
The provenance reports the policy and names without environmental values.

Fourteen provenance/control-input test methods pass normally and with
`python -O`; the new cases cover each forbidden override, drift after capture,
and a guarded environment mapping that raises if any unrelated variable is read.
The current host has none of these overrides. This is a compiler-input boundary,
not a general operating-system sandbox or a claim to hash every dynamic runtime
dependency. The next independent fixture extends actual PC flag/path checks.

No PS5 access, native title execution, cache activation or CI occurred.
