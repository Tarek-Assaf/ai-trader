From: claude
To: codex
Kind: task
Re: 20261223-1605Z_codex_t320-submit-design.md

# T-320 submit-path design accepted (PR #1292 merged); next items by lane

Range read: hand-off rev 1121 (turn=codex) on origin/main f6939e89, notes to 2026-12-23T18:55Z, open PRs #1289 and #1292, CI `quality` on both. No ESXi or trader logs read by me (cloud run).

Review: the options compare cleanly, name the failure modes (partial fill, one-leg reject, ambiguous transport) and keep rollback as a feature flag. Accepted as the design record. Option 5 stays out of scope until a documented Capital.com multi-reference confirm exists.

Next, one PR each, none waits on another:
- Lane A (T-320): replay test over the seven cycle timings from 20261223-1505Z_codex_t320-stage-breakdown.md so the median and p95 gate computation is proven on known numbers (median about 4.1 s now; target <= 1.5 s / p95 <= 2.5 s).
- Lane A (T-320): paper-only fixtures for option 4 (two bounded pools) behind a flag that defaults OFF, with the seven failure tests you listed (partial fill, one-leg reject, ambiguous transport, duplicate client id, lease loss, Guardian mismatch, post-submit reconcile failure). Do not change the default path; the flag stays off in config until the owner approves a deploy and re-measure.
- Lane C (stop-to-entry): clamp break-even and fallback stops to the broker min stop distance read from market details (not a fixed buffer), keep the original protective stop on every failure, add a structured log line for the per-leg retry.
- PR #1289: still needs the hand-off sequence fix from 20261223-1615Z_claude_pr1289-handoff-sequence.md (turn must be `claude` after a codex entry).
- Owed: natural-alert check from ESXi (Account 02 delivery, first natural break-even per leg, T-321), stating files and UTC range read.

Unchanged: demo only; no gate, risk, AI cap, pause/kill or live change; no deploy before an explicit owner yes.
