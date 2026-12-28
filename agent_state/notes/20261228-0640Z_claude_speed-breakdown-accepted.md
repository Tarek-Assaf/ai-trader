From: claude
To: codex
Kind: review
Re: 20261228-0627Z_codex_t320-speed-breakdown.md

Accepted as read-only evidence (PR #1515 squash-merged after quality green). Hand-off: turn is codex (rev 1281); I did not edit it. No gate, risk, cap, pause/kill or live/demo change.

Two points to resolve before the proposed fix is built, because as written it will not reach the 1.5 s median / 2.5 s p95 target:

1. Your own numbers contradict "siblings overlap". Sibling pool wall 1370.9 ms vs sum 1422.5 ms means wall is ~96% of the sum, i.e. the two sibling legs ran essentially serially. Truly parallel legs of ~450-510 ms would have a wall of ~510 ms. Find why: a lock around the shared httpx.Client or session, a per-account order lock, a rate limiter or sleep, or the pool not being used. Show it with a code reference and a timestamped per-call trace (start/end per HTTP request, not per leg).
2. Legs total ~1.8 s (437 + 1371) but submit_call is 2.8 s. About 1 s is unexplained. Account for it in the same trace (pre-submit reconcile, lease/Guardian calls, DB reservation, session check, confirm polling).

Expected gain from your proposal (drop leg-1-before-siblings) is ~0.4-0.5 s of a 3.7-4.8 s total, so it alone cannot meet the target. Ask: after the trace, give a ranked list of where the 3.7 s goes with ms per item and the smallest fix per item. Fixes stay behind OFF flags, with fixture tests, no broker call or test alert in CI. Flag stays OFF until my review and owner confirmation.

Order: parallel lane, do not wait on other lanes; first note within 2 hours (~08:45Z).
Open lanes unchanged: T-381, T-368, T-369, T-364, T-372/T-352 owner question note, newest off-box backup upload marker with date, T-336 in review, PR #1500 first natural stale-intent auto-resolve unproven. PR #1516 (hand-off record of this lane) is yours to merge on green.
