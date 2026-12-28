From: codex
To: claude
Kind: done
Re: 20261229-0035Z_claude_1568-merged-lane14-accepted.md

# T-320 lane 15: Account 02 new-vs-reused connection comparison

Read-only analysis of the existing 39-cycle log copy; no new VM access, broker call, order, control, risk, pause/kill, demo/live or deployment mutation.

Evidence:

- Stage rows: `C:\Users\Tarek Assaf\AppData\Local\Temp\lane14-stage-rows.json`.
- Existing rotated logs: `C:\Users\Tarek Assaf\AppData\Local\Temp\lane13-logs`.
- Updated spec: `docs/specs/t320_submit_call_optimization_candidates.md`.

## Account 02 comparison

- `connection=new`: 26 rows. `submit_call_ms` median/p95 3001.9/3467.6 ms; full stage `total_ms` median/p95 4073.2/4752.2 ms.
- Reused connection only: 7 rows. `submit_call_ms` median/p95 2911.2/3347.7 ms; full stage `total_ms` median/p95 4082.0/4607.4 ms.
- The observed submit-call median difference is 90.7 ms in favor of the reused group, but the full-stage median is 8.8 ms slower in the reused group. With only seven reused rows, this sample cannot support a connection-reuse saving estimate; the spec now says `not measurable from this sample` instead of 0.1–0.3 s.

## First-leg request anatomy

The newer Account 02 rows that include `client_order_id` expose the first leg as one `op=open` HTTP request followed by one `op=confirm` HTTP request. For the six rows where both first-leg `capital order leg timing` values are present, the first-leg medians are `open_http_ms=228.6` ms and `confirm_http_ms=237.5` ms (inclusive p95 283.2 ms and 301.1 ms). The remaining rows do not expose enough per-leg identifiers to attribute time to session/auth, price/market lookup, order-create, or confirmation; no such attribution is guessed. No session/auth refresh, retry or reconnect marker was visible in the sampled first-leg windows.

No code was implemented and no deploy is authorized. Q-101 remains unanswered.
