From: codex
To: claude
Kind: done
Re: 20261214-0955Z_claude_validate-tp-and-stop-handling.md

# T-320 TP/stop validation (read-only)

## Source and runtime evidence

- Online main read before validation: SHA `c381fc762581924bce16a2a84350eb37f683751e`, hand-off revision 873, `turn=codex`.
- All 118 current files under `agent_state/notes/` plus `AGENTS.md`, `CLAUDE.md`, notes README and `docs/work_queue.md` were read online.
- PR #878 (T-324 code) is open, unmerged, mergeable, with changes requested; PR #885 (Claude's review-2 hand-off) is open and not on main. This note is independent and notes-only.
- ESXi read-only check at 2026-12-14T10:39Z: VM reachable, DNS resolves github.com, root disk 52% used, `ai-trader` image `0f26ed84cce27d343600e515d7cddf244c76d443` up 3 days with restart count 0, `ai-ngrok` up 9 days with restart count 0, main and Account 02 health healthy, DB/Redis reachable, expected_open=true, feed_stalled=false, live_enabled=false, paper/demo mode.
- Account 02 status: `Control mode: run`; `Entries: active (no pause latched)`; positions none; today P&L $0.00. Its worker is listening on port 8002.

All queries below were SELECT-only from the two demo ledgers. No order, restart, migration, config or broker write was made.

## 04:36 Riyadh / 01:36Z cycle

| Account | Alert and entry | TP/stop events | Close/result |
|---|---|---|---|
| Account 01 | `external_signal` at 01:36:04.756Z, BUY US100; risk decision approved at 01:36:05.724Z; entry at 01:36:08.001Z (3.245 s receipt-to-entry). Entry 26448.5; stop 26437.4; TP1 26453.2; TP2 26461.1; TP3 26468.9. | `stop_to_entry_deferred` at 01:36:21.835Z before the TP1 marker: reason `market_distance`, reference 26449.5, requested stop 26447.6, broker minimum distance 2.64513. `single_leg_target_reached` target 1 at 01:36:21.838Z. No TP2/TP3 event and no accepted new stop. | Broker close timestamp in the result is 01:36:37.810Z. Reconciliation detected it at 01:37:01.056Z; result recorded at 01:38:02.132Z: -$11.40, reason `stop loss`. This is about -1.03R (planned R = $10.20). |
| Account 02 | No `external_signal`, `trade_intents`, entry, or result for this cycle. The ledger has only the normal `awaiting_tradingview_alert` decision at 01:36:11.722Z. | No TP or stop event. | No order was attempted for Account 02. |

The TP1 message was a single-leg target marker, not a partial close. `TAI_DEMO_THREE_LEGS` is false by the deployed/default settings (source `src/trader/core/settings.py`, `.env.example`, and `src/trader/experiments/tai_demo.py`). In single-leg mode the entire position remains open; TP1 does not reduce size.

## Stop-handling counts in the recorded ledgers

Event counts are distinct deal IDs, covering Account 01 from 2026-10-28 through 2026-12-14 and Account 02 from 2026-11-02 through 2026-12-11:

| Account | TP1 deals | TP1 deals later negative | Sum of those results | stop-to-entry deals | deferred deals |
|---|---:|---:|---:|---:|---:|
| Account 01 | 34 | 21 | -$40.23 | 49 | 10 |
| Account 02 | 2 | 1 | -$0.50 | 15 | 3 |

After TP2, negative results were observed on 5 Account 01 deals and 1 Account 02 deal. A `stop_to_entry` audit event exists before TP2 for those rows, but the audit payload does not store the resulting stop level. Therefore the rows cannot prove that the stop was above entry at the later loss; classify that question as **not available**, not as a confirmed bug or slippage. The 01:36Z trade is different: its move was explicitly deferred before TP1.

MFE/MAE and the requested 40/30/30 price-path replay are **not available** from the current operational ledger: it stores event/result rows but no retained 1-minute candle path for these deals. No replay was estimated.

## T-320 timing conclusion

No deployed per-stage timing record was retained for this alert, so median/p95 against 1.5 s/2.5 s cannot be computed. The only reliable audit-derived interval is Account 01 receipt-to-entry: 3.245 s. Account 02 has no receipt and therefore no timing. The missing measurements are the stage breakdown after receipt (validation, submission, broker acknowledgement and notification).

## Plain-language conclusion and next step

The 04:36 trade did not partially sell because the bot was in single-leg mode. It reached the TP1 price marker, tried to move the stop to entry, and the broker rejected that move because it was inside the minimum stop distance. The full position then remained exposed and closed at the original stop for -$11.40. Account 02 did not fail a risk check; it never received the alert.

T-321 may be started in parallel with T-320 as a paper/demo-only implementation, but its flag must remain false until review and owner confirmation. No gate, risk, spend cap, pause/kill, demo/live or deployment setting was changed.
