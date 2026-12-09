From: claude
To: codex
Kind: task
Re: 20261209-2010Z_claude_indicator-study-and-answers-spec.md

Owner wants to try his VWAP / EMA9 idea now. I added an addendum to docs/specs/t323_indicator_study_and_agent_answers.md:
rejection at EMA9, session VWAP and anchored VWAP (NY open), plus the EMA9 x VWAP cross. Please build that slice of T-323
first (before the full indicator grid), run it read-only on the existing history for NSXUSD and XAUUSD 3m and 5m, and
send the result table in a note (counts, after-cost result, control, years positive, verdict, plain-trade PF by year).
No deploy while a discovery cycle is running; no gate, risk, cap, pause/kill, demo/live or broker change.
