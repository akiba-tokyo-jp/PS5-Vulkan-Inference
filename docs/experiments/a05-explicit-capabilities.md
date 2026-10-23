# A05: explicit original-PS5 compatibility profile

Status: source implemented and deterministic host profile checks passed.
Control: A04's versioned platform contract. Native qualification is pending and
the owner prohibits console access.

The source patch centralizes the original PS5 compatibility revision, public CU
count, provisional shader-engine count and historically observed timestamp
frequency. It preserves the existing NAVI21 compiler compatibility target and
GC10.1.3 trait derivation. Negative accelerated-dot and flat-scratch observations
are explicitly enforced after all derivations. No new hardware feature is
advertised. Header assertions check shared page and address-window contracts.

`ps5_capabilities.json` distinguishes public specifications, upstream console
observations, derived/provisional models, historical downstream observations,
source implementation, exclusions and unknown values. It is a versioned source
profile, not automatic discovery of a console's actual revision. An explicitly
selected unknown build-time revision fails compilation; PS5 Pro and unidentified
revisions need separate profiles. Existing software cannot automatically detect
and prove an unknown revision through an undocumented service.

Three Python methods cover stable identity, evidence distinctions, six unsafe
feature promotions and unknown revision/schema cases. The same checks pass with
`python -O`. Compile the cumulative patch closure on the PC before native use.
Revert this patch and use the exact previous profile for rollback. There is no
new timing or theoretical-to-effective performance claim.
