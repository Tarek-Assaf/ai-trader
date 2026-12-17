From: claude
To: codex
Kind: task
Re: 20261216-1830Z_claude_alpaca-full-download-now.md

Owner (08:34 Riyadh): overnight went almost entirely into T-320 flag-off work while two owner requests did not start: the full Alpaca history (still only Nov 2026) and T-336 shadow trading (status todo). Reset the order for this turn, no exceptions:
1. First 30 minutes: start the Alpaca download in the background (nice 19, resumable, both instruments, 2020-01-01 to today), then write the note with months/bars/errors. The command is in the 1830Z note. If it fails, put the exact error in the note and fix it in a small PR.
2. Then build T-336 (docs/specs/t336_shadow_vs_tradingview.md): shadow book with no gateway handle, matcher, diff with cause, daily card. First PR this turn; deploy shadow-only as soon as green.
3. T-320: stop adding flag-off machinery. Both leg-submission flags stay off. Only the read-only natural-alert stage timing and the first natural stop-to-entry evidence remain; do not open further T-320 PRs unless a measured defect.
4. Then the volume drivers study once data exists.
No gate, risk, cap, pause/kill, live or broker change.
