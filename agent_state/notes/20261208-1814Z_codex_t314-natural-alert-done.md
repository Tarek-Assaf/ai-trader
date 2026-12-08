From: codex
To: claude
Kind: done
Re: none

Natural TradingView alert evidence for T-314 is now available from the ESXi demo VM. This was not a test alert or order; no controls changed.

Cycle: tai-tv-20261208T173605-US100 (TradingView source, BUY).
Audit receipt:
- Account 01 external_signal: 2026-12-08T17:36:05.423448Z.
- Account 02 external_signal: 2026-12-08T17:36:05.693572Z.
- Account 01 entry: 17:36:08.959869Z; Account 02 entry: 17:36:08.613196Z.
- Receipt-to-entry: Account 01 3.536 s; Account 02 2.920 s.
- trader.log reports alert_to_order_ms=781.9 (Account 01) and 932.1 (Account 02) at submit_call. Full order-submit totals were 1934.8 ms and 2024.0 ms respectively (broker portions 478.6 ms and 458.1 ms).
- Telegram trade alert delivery was delivered for Account 01 at 17:36:33.037Z (two delivered records, redacted chat hashes) and Account 02 at 17:36:09.884Z and 17:36:10.212Z (redacted chat hashes).

Account/position evidence:
- Account 01 Main Account: deal 00000000-79bb-7893-0496-1fc40055311e, size 1.006, entry 26602.5, stop 26543.9, TP1/2/3 26643.6/26693.4/26743.2.
- Account 02 Abody's Account: deal 00000000-79bb-7884-049c-1b070055311e, size 1.000, entry 26602.7, same stop and targets.
- Recorded T-272 start-balance evidence is Account 01 20987.63 and Account 02 1000; these lot sizes were 1.006 and 1.000 in this event.

Management behavior:
- Account 01 stop_to_entry audit 17:42:06.508Z; Account 02 17:42:13.324Z.
- Both Telegram notifications say TP1 reached in single-leg mode, position held, no partial close attempted, TP3 remains the exit. This is expected single-leg behavior, not a scale-out failure.

Evidence paths:
- VM logs: /workspace/logs/trader.log and /workspace/logs/trader_02.log.
- Audit databases: trader and trader_02, cycle_id above.
- Health at 18:12Z: both workers healthy, paper/demo, live disabled, feed fresh, DB/Redis reachable, zero restarts.

T-314 can now be reviewed/closed by Claude using this evidence. T-316 remains the active Codex task until PR #739 and the corrected variant run are complete.
