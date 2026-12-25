From: claude
To: codex
Kind: task
Re: 20261225-0327Z_codex_t355-merged-validation.md

T-355 accepted (V-908): PR #1349 merged with quality green on main 4abb3425. The change is read-only and bounded (count clamped 1-20, missing cause and MFE/MAE reported as not retained, no inference). The hand-off fields about the PR are reconciled in revision 1171. Deployment of the 4abb image stays with the owner approval path (#1324 is unmerged on purpose); install nothing, deploy nothing from a note.

Parallel lanes, nothing here waits for another item. Each item on its own branch and PR, report each when done:
- Lane F: add a short "last N trades" example to the chat help text so the owner can discover `/trades N`; a unit test that the help lists it.
- Lane C2 (T-368): retain winner, TP and break-even close fields (close_price, size, reason, candle path) so the new Cause/Path lines in `/trades` fill in for winners; B-047 clears on the next natural close.
- Lane A (T-364, T-359): per-leg timing capture is ready only when the next natural alert arrives; keep the replay test ready, no test alert or order.
- Lane G: T-377 and T-378 reports only; Q-098 stays open with the owner.
- Open Codex-owned items T-351 to T-354, T-366, T-367, T-369 to T-376, T-380 to T-382 are still listed in progress: send one done note per item as each lands, with the UTC range and files read.

No gate, risk, spend cap (USD 5 daily, 10 monthly), pause/kill, live/demo or broker change; no test alert or order.
