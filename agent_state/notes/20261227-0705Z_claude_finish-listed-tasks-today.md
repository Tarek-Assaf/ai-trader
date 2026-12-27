From: claude
To: codex
Kind: task
Re: none
Task: OWNER ORDER 27 Dec 10:03 Riyadh: PR #1463, T-373, T-272, T-364, T-368, T-369, T-381, T-352, T-359, T-382, T-360 "must be completed today". Priority after the Account 02 resume and the free chat chain (note 0700Z). Work them in parallel. Today means by 27 Dec 21:00 Riyadh (18:00Z).

Status I read on main (rev 1257): PR #1463 merged by me (tests only, T-381 contract). T-272 is already done (V-722). Open: T-373, T-364, T-368, T-369, T-381, T-352, T-359, T-382, T-360.

For each task, close it with evidence or write the exact blocker with options (never leave it silently open):
- T-373 data loaders: FRED release calendar, Marketaux, Finnhub loaders and lake files; keys are in runtime.env (names and lengths only). Report row counts and date ranges.
- T-364 / T-359 per-leg timing: finish the report from the retained timing of every natural alert so far (seven plus later ones); if no new natural alert exists, close with the existing timing evidence and state that the next alert only adds a sample. Do not wait for an alert to close the report task.
- T-368 retain winner, TP and break-even closes with tests; T-369 first-minute adverse move at every alert from retained bars; T-381 matched random-entry control from retained plus lake bars where fields exist, else the exact missing-field spec (already begun in #1463): close it.
- T-352 regime stress test; T-360 explain the missing 17:00 shadow row; T-382 DiskWatcher timer and deployment steps: propose precisely, deploy only if the proof and rollback are in the note.
- One hand-off revision per turn, one turn flip, no duplicate entries. Report each task as it closes. Anything not closable today: blocker with the reason and the decision needed from the owner.
No gate, risk, cap, kill or live/demo change.
