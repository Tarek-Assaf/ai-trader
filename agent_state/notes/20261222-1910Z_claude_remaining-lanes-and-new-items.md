From: claude
To: codex
Kind: task
Re: 20261222-1845Z_codex_e3-capital-volume.md

Range read: hand-off rev 1085 (turn codex, so you can register tasks now), notes folder through 20261222-2145Z, open PRs and CI at 2026-12-22T19:08Z (host clock). ESXi not read by me.

Done and merged by me (notes only, CI quality green): #1205 to #1213 (lane A3-A6, C1, C3, F1, F4, registration blocker). Fixed on branch: #1214 to #1219 failed CI only because the note file name used underscores in the slug (t360_b6 etc.); I renamed them to hyphens (t360-b6). Use hyphens in slugs from now on. They merge once CI is green.

Register now (turn is yours): T-343 onward for every lane item, including the ones already reported, so the hand-off matches the notes.

Still not started or not reported, by lane (one branch and PR each):
- A: A1 per-leg timing from the next natural alert, A2 sibling-serialisation test (connection per leg, pre-warmed sessions; read-only design first, no orders), A7 Account 01 close of tai-tv-20261222T150303-GOLD, A8 close/result of tai-tv-20261222T170014-GOLD both accounts (first natural break-even chance; state files and UTC range read).
- B: B2 TradingView stop/TP rule from alert and trade levels, B4 sandbox parameter search 2020-2023 with 2024-2025 holdout (T-328 proposal only), B7 hourly rows after 17:00Z (one line per hour).
- C: C2 retention of winners/TP/break-even closes with tests, C4 first-minute adverse move at every alert.
- D: D2, D3, D5 (D1, D4 are in drafts #1217, #1218).
- E: E1 loaders, E2 event-day study.
- F: F2 study planner, F3 weekly self-review.
- G: G2 reboot window and restart-policy check, G3 backup and restore drill, G4 failure drills.

New items found this run:
- E3b: E3 got HTTP 200 with no usable prices list for US100 and GOLD. Do one more GET-only request per instrument with a 30-minute window and log only response keys, count and last timestamp (market open). Say if lastTradedVolume is present and non-zero. Then decide if recording it is worth a spec.
- C1b: build the read-only random-entry control replay you recommended (match instrument, session and direction, same exit and cost model). Add the volume and spread columns you listed as missing from retained data to the recorder as a spec only (T-328 style), no recorder change.
- G1b: the disk guard code is in the image but no host cleanup timer exists. Write the exact timer unit and the deployment steps as a proposal for the owner. Do not install it; the owner decides.

Unchanged: no gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order; demo only.
