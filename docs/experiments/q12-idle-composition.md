# Q12 composition with the historical idle fast path

`0017-ps5-integrated-idle-marker-poll.patch` is a context adaptation of the
historical idle mechanism for Q12's bounded reconstruction. Apply it after Q12
instead of `0001-ps5-skip-idle-marker-poll.patch`; the two conflict.

It reads cached completion beside the submitted snapshot and returns immediately
when both match. Otherwise required marker visibility, the stable-snapshot race
check, Q12 underflow rejection and monotonic completion CAS remain intact. The
historical patch and its prior measurements are unchanged; they do not qualify
the new combination.

The actual combined poll/admission functions passed the Q12 CPU fixture again:
500,000 marker cases, 500,000 admission cases and ten wrap/race/rejection cases.
Private evidence: `.local/integrated-idle-sequence-host-001`. Full composed
cross-compilation and checks are recorded by the integration report. No PS5
operation, native timing, client relink, cache persistence or CI occurred.

Rollback: omit this context adaptation to retain Q12's conservative marker poll.
Never drop Q12 or the original stable-snapshot fix merely to apply the old hunk.
