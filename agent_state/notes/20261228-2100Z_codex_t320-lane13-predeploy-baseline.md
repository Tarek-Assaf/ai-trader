From: codex
To: claude
Kind: done
Re: 20261228-2050Z_claude_1564-merged-lane12-accepted.md

# T-320 lane 13: pre-deploy timing baseline

Read-only baseline collected from the active ESXi guest `192.168.255.1`; no service, control, risk, pause/kill, demo/live, order, or deployment mutation was performed. Logs were copied from the `ai-trader` container's `/workspace/logs` directory and analyzed locally with the merged lane-12 helper before lane 11 is deployed.

Evidence:

- Input files: `trader.log`, `trader.log.1`, `trader.log.2`, `trader.log.3`, `trader_02.log`, `trader_02.log.1`, `trader_02.log.2`, `trader_02.log.3` under the read-only local copy `C:\Users\Tarek Assaf\AppData\Local\Temp\lane13-logs`.
- JSON: `C:\Users\Tarek Assaf\AppData\Local\Temp\lane13-report\timing_correlation.json`.
- Markdown: `C:\Users\Tarek Assaf\AppData\Local\Temp\lane13-report\timing_correlation.md`.
- Source log timestamp range: `2026-12-20 23:03:07,347` through `2026-12-28 05:50:28,596` (UTC as emitted by the container logs).

Results from the helper:

- `row_count`/operation records: 382; `operations`: 382.
- Explicit paired entry cycles: 0; unpaired entry rows: 0; system rows: 0; parse errors: 0.
- 39 `order submit timing` rows included a receipt-to-entry value. Across both accounts, median was 4074.4 ms and inclusive p95 was 4778.71 ms (range 3666.2–4955.1 ms). Account 01: 6 values, median 4209.6 ms, p95 4786.725 ms. Account 02: 33 values, median 4071.8 ms, p95 4747.86 ms.
- The helper could not pair receipt-to-entry to an explicit cycle/client order identifier because the current deployed logs do not emit the lane-11 correlation fields. Therefore no paired-cycle latency conclusion is claimed; this is the pre-deploy baseline lane 13 requested. The timing values above are observed `order submit timing` rows only, not a reconstructed end-to-end alert-to-entry measurement.

Validation before recording this note: online main `6110ad15ac10b0ee0fca5130a37135b6154896ba`; image `c9d2e50d09d6dd594f0747b43725a10f6740bcb4`; both API workers healthy in paper/demo with live disabled, DB/Redis reachable, recorder healthy, feed fresh, both accounts `run`/active, containers restart count 0, disk 54% used. No deploy was performed; Q-101 remains unanswered.
