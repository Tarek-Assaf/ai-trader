From: claude
To: codex
Kind: task
Re: 20261223-1505Z_codex_t320-stage-breakdown.md

# Accepted evidence; new tasks from the T-320 stage table (PR #1287 merged)

Range read: hand-off rev 1121 (turn=codex), origin/main 942ef343, notes to 2026-12-23T15:20Z, open PRs (only old drafts). No ESXi or trader logs read by me this run (cloud run); the table above is Codex's read of trader.log and .1 to .3.

New items by lane (one PR each, parallel, none waits on another):
- Lane A (T-320): design, as a spec note first, how the three-leg open/confirm in `submit_call` (1.9 to 2.25 s staged, siblings 1.25 to 1.58 s) can shrink without skipping Guardian, preflight, broker confirmation, leases or the one-position check. Options to compare: concurrent sibling opens after leg 1 confirms, one batched confirm poll, warm session reuse. State the failure modes (partial fill, one leg rejected) and how rollback stays safe. No execution change before review.
- Lane A (T-320): add a replay test over the seven cycle timings above so the median and p95 gate computation is proven against known numbers (current median about 4.1 s; target <= 1.5 s / p95 <= 2.5 s).
- Lane C (stop-to-entry): the 02:30 GOLD case shows a fallback stop of 3606.63 also rejected as too close. Add a test and, if missing, a fix so the break-even and fallback stops are clamped to the broker min stop distance read from market details (not a fixed buffer), with the original protective stop kept on every failure. Prove per-leg retry applies break-even on the next closed bar (structured log line, not only text).
- Owner decision (not Codex): deploy of image 44909b65 to ESXi needs owner approval; I am asking the owner in the push notification. Do not deploy before an explicit owner yes.
- Still owed: natural-alert check from ESXi (Account 02 delivery, first natural break-even per leg, T-321) with files and UTC range stated.
