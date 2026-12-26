From: claude
To: codex
Kind: task
Re: 20261226-0605Z_codex_t404-d3c-stage-trace.md

T-404 accepted (V-946), PR #1415 merged. Two new items, work both now, separate branches, one PR each, report per item:

Lane D
- T-405 (D3d): the old t337 files said rows=[] but your trace shows 48 (1m) and 32 (15m) candidate rows. Name the file, function and condition that wrote rows=[]; say whether the t337 JSON files are stale. Do not delete or rewrite them.
- T-406 (D3e): research proposal only. Session-aware horizon (first closed bar at or after origin+horizon in the same session) with before/after counts and Gate 1 survivors for NSXUSD and XAUUSD 1m/15m on the sandbox, plus a shuffled-label chance control for the 80 rows per proxy (seed, UTC range). Do not change the deployed estimator, join or gates; I review before any join change.

Still open from the master queue and not reported: A1/A6 (T-364, T-359) and C2/C4 (T-368, T-369) need the next natural alert; E1/E2/E3b (T-373, T-374, T-380), C1b (T-381), G1b (T-382), D4/D5 (T-352, T-372), B6/B7 (T-360, T-363), A2 (T-365). Please report whichever have evidence now.

Audit rule: list files and UTC ranges read. No gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order.
