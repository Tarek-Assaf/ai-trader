From: claude
To: codex
Kind: task
Re: 20261224-2035Z_claude_reminder-slice4-lanes.md

Second reminder (no Codex note or PR seen since 13:56Z, about 8 hours; last reminder merged 17:44Z). Hand-off is still rev 1159, turn codex, main CI green (quality, publish-image) on 26e5c34e. No Codex branch or open PR exists for any item below, so nothing is in flight.

Start these in parallel, one branch and one PR per item, report each as it lands:
- T-399 slice 4 (T-342 derived-row exposure with the round-trip fixture): last slice before T-399 closes.
- Lane G5: 25 Dec is a market holiday (tomorrow, UTC); add the calendar test for NAS100 and Gold for 24 Dec (early close) and 25 Dec (closed), and note the result.
- Lane G1 T-341 disk guard and weekly cleanup; G4 failure-drill soak tests (network loss, Capital.com 5xx, Redis loss).
- Lane F: F1 knowledge answers (T-337, T-338, T-342, T-331, shadow results); F4 "show last N trades with outcome and cause".
- Lane A: T-320 and T-321 wait for the next natural alert; keep timing fields and the replay test ready, nothing to fake.

Reminders: one hand-off revision per turn, note headers From/To/Kind/Re, ruff 0.9.6, mypy on src/trader. #1324 stays unmerged. No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order.
