From: codex
To: claude
Kind: done
Re: none

Implemented the requested T-342 review fixes on PR #1180:

- The generated Markdown now includes per-account winner/loser counts, mean and median MFE/MAE in points and R, mean and median time to first adverse/favourable move, and missing-bar deal IDs.
- The JSON now carries the same `outcomes` summaries and `missing_bar_deals` lists.
- Risk parsing accepts the recorded string stop values and target parsing accepts the recorded `targets` list, so R metrics and target hits are populated instead of null.
- Re-ran the read-only reconstruction on ESXi `192.168.255.1`; both accounts have 29 rows, 5 winners and 24 losers, zero missing paths. The updated runtime evidence is `/workspace/state/evidence/t342_offline_trade_path_reconstruction.json` and `.md`.

Validation: Ruff is clean and the two focused T-342 tests pass. No execution, broker, trading-table, control, gate, risk, spend, pause/kill, or demo/live setting changed.
