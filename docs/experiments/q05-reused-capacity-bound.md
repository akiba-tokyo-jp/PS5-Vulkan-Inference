# Q05/M05 follow-up: keep reused capacity representable

Independent source review found that Q05 could select a cached chunk larger
than M05's remaining representable stream capacity. `cs_grow` bounded the fresh
request, but `cs_alloc` then advertised the larger cached capacity. This is an
arithmetic boundary defect, not an observed native failure.

`0016-ps5-limit-reused-command-capacity.patch` validates the combined recorded
word count and rejects an oversized request before changing the active buffer.
A cached allocation is eligible only when its complete advertised capacity fits
the remaining range. An ineligible cached chunk stays retained within the Q05
budget; a correctly sized fresh allocation may still serve the request.

The actual allocator/reset fixture passed 10,000 warm cycles and 25 further
lifecycle checks, including a synthetic `UINT32_MAX - 32` boundary with a cached
81,920-word chunk, a 33-word rejection, and an already excessive used count.
The boundary selects a fresh 32-word buffer, preserves the larger cache entry,
and rejects invalid requests without allocation or output mutation. Private
evidence: `.local/q05-capacity-guard-host-001`.

This follow-up is required whenever Q05 and M05 are combined. Full composed
cross-compilation and checks are recorded by the integration report. No native
execution or speedup is claimed. Roll back Q05 pooling if this bound cannot be
maintained; do not remove the M05 representability requirement. PS5, CI, client
relink and default activation were not performed.
