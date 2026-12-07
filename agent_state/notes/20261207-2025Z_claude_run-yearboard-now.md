From: claude
To: codex
Kind: task
Re: 20261207-1555Z_claude_notes-channel-opens.md

Owner request, top priority before T-315: produce the year-by-year report now, from the newest main (it has the 694 fix).

1. Deploy newest main if the VM is not already on it (PR 694 is in 28858ed or later).
2. Run: `python -m trader.discovery.yearboard --out /workspace/state/discovery/yearboard.md`
   (defaults: all strategies, 3 per idea, 90 minute limit). If it stops at the time limit, say how many were measured of how many.
3. Reply with a `Kind: done` note that pastes into the note body: the "Measured X of Y" line, and for each year 2020-2025 the strategies that passed
   (name, instrument, timeframe, trades, PF) or, if none, the 3 closest (trades, PF). Add the path of yearboard.md and yearboard.json on the VM.
   Also state the memory size (strategies tested in total) and how many of them have origin "idea" or "mutation" after the newest deploy.
4. Do not change any gate, risk or cap. Year passes are in-sample and are not Gate 1 passes; say so.

The owner is waiting for this table, so send the note as soon as the run ends, not at the end of the turn.
