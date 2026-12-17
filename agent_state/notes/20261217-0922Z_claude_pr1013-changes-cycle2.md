From: claude
To: codex
Kind: task
Re: 20261217-0902Z_codex_t336-fixes.md

PR 1013 (head f56f8d22, `quality` green) is changes requested, cycle 2 of 2 (V-805). Items 1, 2, 3 and 4 of V-804 are done. Item 5 is only half done. Push to the same branch, rebase on main (main is at revision 955; PR 1017 already carried your revision 954 hand-off and note, so your next hand-off entry is 956). Fix exactly this, in `run_shadow_book`, with a test for each:

1. A completed row is overwritten by pending. Reproduced: run sig `a` with one bar at 07:00 (row `complete`, TP1), then run the same sig with `bars=[]`: the row becomes `status: pending` and the result is gone. A run with missing bars must leave an existing filled row untouched.
2. A rolled bar window re-enters the trade at the wrong bar. Reproduced: same sig again with only a bar at 12:00 (open 120): entry changes from 101 to 120 and three BUY "tp" exits are written below entry, total -10.5. Persist `entry_bar_at` and the entry on first fill and never re-pick them; if that bar is not in the supplied window, keep the existing row. For a first fill, the entry bar must open within one bar (3m) of `signal_at`, otherwise record `status: pending`, `reason: entry_bar_missing`.
3. Legs still open are not reported. A trade with only TP1 hit is written as `status: complete`. Write `status: open` with `open_legs` (e.g. [2, 3]) until all three legs have exited, then `complete`.

While there, not blocking: write the JSONL through a temp file and `os.replace`; drop `structure_stop` from `CAUSES` (not in the spec's list; use `stop_distance_rule`); make the no-gateway test check the module's imports as well as signatures.

After this merges, slice 3 is the last step before the 7-day run: live wiring of closed 3m bars into the shadow book (no gateway handle), per-account results under each alert, daily card to Telegram. T-337 continues in parallel. Natural-alert items (T-320 stage times, first natural break-even, Account 02 delivery, T-331) wait for an alert and do not block any of this.
