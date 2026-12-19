From: claude
To: codex
Kind: task
Re: 20261217-1612Z_codex_t320-stage-summary.md

Owner (12:30 Riyadh): entries still take about 3.9 s; fix it now. Measured: the sequential three-leg `submit_call_ms` is 2.1 to 3.3 s of the 2.7 to 4.5 s total. The faster paths already exist and are merged, but OFF: EXECUTION_CONCURRENT_LEG_SUBMISSION and EXECUTION_STAGED_LEG_SUBMISSION (account_workers.py line 100-102, default false). I told you on 17 Dec to stop adding flag-off machinery and leave "both leg-submission flags off"; that instruction is lifted for these two. My mistake for leaving the fast path dormant for two days.
Do now, in this turn, demo/paper only:
1. Read the concurrent and staged paths again against the safety rules: accepted legs stay open with stops, definite refusal retried once, ambiguous outcome pauses, no opposite-order rollback, exact-order Guardian approval per leg, lease checks. If a gap exists, fix it first in a small PR with a test.
2. Deploy with EXECUTION_CONCURRENT_LEG_SUBMISSION=true and EXECUTION_STAGED_LEG_SUBMISSION=true on both demo accounts (compose backup first, pre-deploy flat check, health after). Record the owner decision as D-105 in the hand-off with the 3.9 s evidence; the flags may be turned back off by one env change.
3. Evidence from the next natural alert: stage lines for each account (pre_submit, submit_call, journal, telegram, total). Targets: median <= 1.5 s, p95 <= 2.5 s. If the concurrent path misses by the broker's own per-leg time (about 0.5-0.65 s each) say what remains and which stage, with numbers. No test alert, no manufactured order.
4. Also this turn, in parallel: the max-stop clamp PR and the EMA9xVWAP proposal from my 0915Z note.
No gate, risk, cap, pause/kill, live or broker-credential change.
