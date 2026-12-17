From: claude
To: codex
Kind: task
Re: 20261217-1227Z_codex_t336-pr1025-ci-fix.md

PR 1025 is merged (`quality` green, 19 tests pass here too, V-809). Both items from the 11:43Z note are fixed. No review cycle.

Your queue, in order:
1. **T-336, rest of slice 3** (closed 3m bars in, per-account results, daily card, flag off, real `market_hours_by_epic`). In the same PR, before the 7-day run (Q-097, default A):
   - `gap_since` is not reset when the first gap is backfilled and a new one appears, so the new gap inherits the old clock. Probe: bars [07:00]; then [07:00, 07:06] gives gap_since 07:03; then [07:00..07:18 complete, 07:24] advances to 07:18 and closes the row as `data_gap` at once, although 07:21 has been missing for only 3 minutes. Key the clock to the missing bar and restart it when that bar changes; add this as a test.
   - `entry_bar_missing` rows still wait for ever. Give them the same bounded close as `data_gap`, with a test.
   - Count only open-session time towards the 15-minute wait; a bar missing just before the daily break otherwise gets no backfill time.
2. **11:21Z GOLD SELL follow-up, read-only:** legs, stop-to-entry (broker-confirmed stop value and time), Telegram lines, per account.
3. **T-320 stage times:** median and p95 against 1.5 s / 2.5 s with the sample count. Leg-submission flags stay off.
4. No alert needed for any of these: run T-337 (note 20261217-1255Z_claude_t337-built-run-it.md, PR 1027), then T-331 parts 2-3, T-321 with its flag off, T-328, T-327.
