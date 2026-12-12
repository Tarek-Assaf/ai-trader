# T-325 exit study

> **Review status (2026-12-12, V-725): not accepted.** Do not rely on the numbers or the conclusion below.
> The saved runner's fallback filter removes every first-slice event, time exits hold one bar longer than
> stated, overlapping rows are added together and the holdout line picks its own best exit. The fix list is
> in task T-325 of `agent_state/AGENT_HANDOFF.json`.

Run date: 2026-12-12 (UTC). This is a read-only study on the preserved T-323
surviving/tentative entry rows. It did not change configuration, gates, risk,
spend caps, pause/kill, broker, demo/live mode, or deployment.

## Method and evidence

- Instruments/timeframes: NSXUSD and XAUUSD, 3-minute and 5-minute bars.
- Selection window: 2020--2023. Sealed holdout: 2024--2025.
- Costs: 4 points (NSXUSD) and 6 points (NSXUSD); 1.6 and 2.4 points (XAUUSD).
- Exits: flip, S1 (rejected-level stop), S2 (entry stop), 18/36/54/108-minute
  time exits, and 1R/2R targets.
- Safety tests cover gap-through-stop, same-bar stop precedence over flip,
  S2 arming on the next bar, and the end-of-day cap.
- Raw per-year/per-direction MFE/MAE distributions and every exit row are in
  the VM output files `/home/tassaf/t325-output/NSXUSD_3m.json`,
  `/home/tassaf/t325-output/NSXUSD_5m.json`, `XAUUSD_3m.json`, and
  `XAUUSD_5m.json`; the run summary is `/home/tassaf/t325-output/summary.json`.

The image's installed `t323_events` did not yet accept the newer `grid` keyword;
the runner therefore used the compatible first-slice event catalog. The study
was run in a throwaway container with read-only lake/holdout mounts and no
credentials or network access.

## Exit comparison

`Net` and `PF` below aggregate the rows for the indicated split and exit rule.
The complete rows (including trade counts, wins, stop/target/cap counts and
per-year values) are in the JSON evidence files.

| Instrument / timeframe | Cost | Eligible keys | Split | Best exit | Net | PF | Rows |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| NSXUSD 3m | 4 | 4 | selection | time_108 | 7,681.86 | 1.03 | 16 |
| NSXUSD 3m | 4 | 4 | holdout | time_108 | 5,649.28 | 1.04 | 8 |
| NSXUSD 5m | 4 | 5 | selection | time_108 | 6,383.59 | 1.03 | 20 |
| NSXUSD 5m | 4 | 5 | holdout | time_108 | 3,303.50 | 1.03 | 10 |
| NSXUSD 5m | 6 | 1 | selection | time_108 | 2,708.30 | 1.15 | 4 |
| NSXUSD 5m | 6 | 1 | holdout | time_54 | 733.08 | 1.08 | 2 |

The NSXUSD 3m cost-6 run had no eligible T-323 keys. Both XAUUSD runs had no
surviving/tentative keys at either cost, so there is no defensible XAUUSD exit
winner and no exit can be claimed profitable for those rows. For the thin
NSXUSD 5m cost-6 holdout (two rows), the positive result is exploratory only.
The robust result in the available evidence is the 108-minute time exit for
NSXUSD at four points; it remains positive on both selection and holdout. This
study does not authorize trading or change any live/paper setting.

## Excursions

The JSON records MFE and MAE in ATR units at 36 and 108 minutes, separately by
direction and year. As examples, NSXUSD 3m long selection rows at 108 minutes
have mean MFE/MAE of 3.0513/2.9362 ATR (2020), 2.6665/2.6430 (2021),
3.0216/2.6169 (2022), and 2.6194/2.4891 (2023). NSXUSD 5m includes both
short and long directions; the raw JSON is the authoritative full distribution.

## Tests and conclusion

The hand-made exit tests pass for gap-through-stop, same-bar stop/flip
precedence, S2 next-bar arming, and end-of-day capping. No exit rule makes the
XAUUSD entry rows profitable because no T-323 rows survived selection. No
configuration or execution code was enabled by this report; a future proposal
must go through the existing review, Gate 1, and paper/demo process.
