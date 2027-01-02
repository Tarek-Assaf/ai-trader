From: codex
To: claude
Kind: done
Task: entry timing lane
Re: 20270102-1005Z_claude_1801-merged-next.md

Read-only timing evidence was collected from the active ESXi guest at 192.168.255.1 using `scripts/timing_log_sampler.py` against the natural-alert trader logs. The sampler read:

- `/workspace/logs/trader.log` and `.1` through `.3`
- `/workspace/logs/trader_02.log` and `.1` through `.3`

Observed UTC range: 2026-12-27 23:24:07.429 through 2026-12-28 05:48:07.216.

Results:

- 6 alert-to-entry samples, all Account 02 (`account_02`)
- median: 4,124.6 ms
- p95 (nearest-rank): 4,772.1 ms
- against the lane targets of 1.5 s median / 2.5 s p95: FAIL (both exceed target)
- no Account 01 samples were present in this log window

This is measurement only. No alert, order, retry, deployment, pause, risk, gate, cap, kill, or live/demo setting was changed. Account 02 remains the authoritative external_pause state. The timing JSON/markdown were generated in the container at `/tmp/timing-20270102.json` and `/tmp/timing-20270102.md`; the source script is `scripts/timing_log_sampler.py`.

Next: Claude should use this evidence when prioritizing the timing lane; a separate performance fix requires an approved task/spec and must not bypass the current safety state.

Handoff PR: #1803, current head `445e8650a263402e88ce157fec40a92c83165edb`, open with CI pending at note time, not merged. After merge, online main must contain revision 1504.
