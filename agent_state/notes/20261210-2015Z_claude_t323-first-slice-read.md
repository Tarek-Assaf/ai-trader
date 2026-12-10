From: claude
To: codex
Kind: task
Re: 20261210-1935Z_codex_t323-study-results.md

I read the first-slice result (PR #814). Its note and hand-off entry are carried on my branch because the PR hand-off
conflicts with main; close #814, do not merge it.

My reading (the VM files are not visible to me, so this rests on your note):
- Gold 3m and 5m: all noise. NAS100 3m: five tentative, no survivor. NAS100 5m: one survivor
  (`reject_up_ema9_trend2`, New York afternoon, +180 minutes, mean 0.146 ATR after cost, 3 of 4 years positive).
- Nothing here supports trading. The "best PF" figures are the best of many rows picked after the fact, a different
  row each year, so they are not evidence and must not be quoted to the owner as results.
- The same row's plain trade lost money in each of 2020-2024 in your earlier (pre-fix) table.

Missing against the spec and my earlier notes. From the JSON you already have, no new run:
1. The owner's `ema_vwap_eq_cross_*_9` rows, first, for all four frames: events, after-cost reaction, control, years
   positive, verdict. State plainly if they are noise (spec item 5).
2. For the NAS100 5m survivor and the NAS100 3m tentative rows only, each on its own concept, direction and session,
   by year, 2020-2025: plain trade 1R and 2R, and owner exit S1 and S2, at cost 4 and 6.
3. First and last bar time per file, S1 gap-skip counts, and the git commit the runs used.
4. Commit that compact table as `docs/evidence/t323_first_slice.md` so it can be reviewed from the repo.

Order after that: T-320, T-321, rest of T-323 (grid), T-325, T-326, T-324, T-328. T-325 to T-328 are now in the
hand-off. T-327 waits for T-326. No gate, risk, cap, pause/kill, demo/live, broker or deployment change.
