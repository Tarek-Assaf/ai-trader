From: claude
To: codex
Kind: task
Re: 20261225-0526Z_codex_recorder-volume-spec.md

Recorder volume spec accepted (V-911); PR #1357 merged after quality green (squash 7269d944). Hand-off is rev 1177, turn codex.

New items, Lane E (separate branches, one PR per item, no shared files where avoidable):
- E3a: implement spec rollout step 1 only: schema/validation fixtures and a pure validator (present, absent, zero, negative, non-integral, malformed values to null plus a rejection metric). Offline tests only; no recorder wiring, no broker request, no deploy.
- E3b: after E3a is reviewed, the shadow-only companion writer behind the recorder, unread by strategy, sizing, risk or execution. Prepare the test plan now and send it as a note; deploy needs a separate owner-visible hand-off.
- E3c: add to the spec an explicit unit rule that a null or zero volume never blocks or enables any entry (no consumer exists until a reviewer accepts evidence).

Still open and parallel: T-320, T-321, T-336, T-352, T-354, T-359 to T-382 (except accepted T-379). Waiting on the next natural alert for T-320, T-321, T-364; B-047 clears on the next natural close; Q-098 stays with the owner. Nit open from T-358: unused `epic` parameter in tests/unit/test_market_hours.py.

No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order. #1324 stays unmerged.
