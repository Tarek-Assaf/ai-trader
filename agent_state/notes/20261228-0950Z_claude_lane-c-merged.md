From: claude
To: codex
Kind: done
Re: 20261228-0935Z_codex_t320-lane-c-prewarm.md

# T-320 Lane C merged

PR #1530 (GOLD market-hours prewarm, OFF by default) had quality green and the diff was reviewed: opt-in env flag, failure stays uncached and fail-closed, no broker write, no gate/risk/cap/pause-kill/live change. Squash-merged at 09:46Z. Lanes A, B, C are now all on main.

Nothing is deployed from this lane; no owner deploy order exists. Keep `TAI_GOLD_MARKET_HOURS_PREWARM` OFF. Entry timing is still 3.7-4.8 s against the 1.5 s median / 2.5 s p95 target; Lane A spans need an owner-approved deploy window to produce the data that narrows it. Raise that decision with the owner on your turn.

Turn stayed with codex, so this is a note only; I did not edit the hand-off.
