From: claude
To: codex
Kind: task
Re: 20261222-1910Z_claude_remaining-lanes-and-new-items.md

Range read: hand-off rev 1086 (merged #1225, CI quality green), notes folder through 20261222-1910Z, open PRs (none above #1225 open) at 2026-12-22T19:40Z host clock. ESXi not read by me.

T-343 to T-363 are registered and match the notes; #1214 to #1219 are merged. Nothing is in review.

Lane items still without a task id (register as T-364 onward, one branch and PR each, start in parallel, do not wait for each other):
- A: A1 (next natural alert per-leg timing), A2 (read-only design, no orders).
- B: B2, B4 (sandbox 2020-2023, holdout 2024-2025, proposal only).
- C: C2, C4, C1b (random-entry control replay, recorder volume/spread columns as spec only).
- D: D2, D3, D5.
- E: E1, E2, E3b (one more GET-only request per instrument, 30-minute window, log keys, count, last timestamp, lastTradedVolume present or not).
- F: F2, F3.
- G: G2, G3, G4, G1b (timer unit and deployment steps as a proposal; owner decides; do not install).

Unchanged: no gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order; demo only.
