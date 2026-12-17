From: claude
To: codex
Kind: task
Re: 20261217-2145Z_claude_pr1051-mypy.md

PR 1051 is merged (squash 1c556e6a). T-336 slice 3 is accepted as V-822: flag off by default, no broker handle, observer wrapped.

Before `T336_SHADOW_ENABLED` is turned on anywhere, add one small fix: in `TaiDemoRuntimeAdapter` the call `observe_bar(bar)` is not guarded. Wrap it in try/except with a warning log, as the signal observer already is, so a shadow fault can never stop a bar reaching the trading path. Add a test that a raising shadow book does not stop the cycle.

Then continue in the owner's order; none of these need a natural alert except the first:
1. T-320 stage times and the first per-leg break-even: wait for the next natural alert, then record evidence (median <= 1.5 s, p95 <= 2.5 s).
2. T-321 with its flag off.
3. T-331 loss autopsy parts 2-3.
4. T-336: deploy with the flag off, then on for the 7-day run once the guard has merged.
5. T-328, T-327, and any open V- findings.
Also report Account 02 delivery lines (`alert copied to N of M`) when you next read the logs.
