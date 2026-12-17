# T-337: Volume study on the Alpaca history (research only, read-only)

Data now on the guest: `/workspace/data/lake/alpaca/{NSXUSD,XAUUSD}/1m/YYYY/MM.parquet` (QQQ and GLD 1-minute bars with volume, trades and vwap; 2020-01 to now) next to the HistData price lake. QQQ and GLD are ETF proxies for the Capital.com US100 and Gold; every report must say so.

## Method (reuse `market_study.py`: ATR units after costs, same-session random-bar controls, z with the same multiple-test adjustment, survive needs >= 40 events, mean > 0, >= 4 positive years, horizons 6/12/36 bars, selection 2020-2023, sealed holdout 2024-2025, 3m and 5m)
1. Join: Alpaca minute volume to the HistData minute bars by UTC minute; use only minutes where both exist; report coverage and the largest gap per instrument and year. ETF volume exists in the extended session too; mark regular-hours vs other.
2. Features known at the close of the signal bar only (no look-ahead): relative volume (bar volume / median of the same time-of-day over the prior 20 sessions), volume spike (rel. volume >= 2), true volume-weighted VWAP (session and anchored at the NY open) and the distance of price from it in ATRs, volume trend (3-bar slope), volume at a sweep or a rejection of EMA9/VWAP, climax volume then reversal, and the owner's EMA9 x VWAP idea again with true volume-weighted VWAP.
3. Compare each feature's events with random bars in the same session and with the same events without the volume condition (does volume add anything over the plain event?).
4. Report per market, timeframe and horizon: events, mean move after costs at cost 4 and 6, hit rate, z, years positive, holdout result; the survivors only if they hold in 2024-2025; plus how much of next-move variance each feature explains (R squared, expected to be tiny).
5. Write `docs/evidence/t337_volume_summary.md` and `.json`, plain English verdict first. No broker call, no order, no setting change, no key printed.

## Acceptance
Runs low-priority outside the trading hot path; resumable; CI green for any code; tests for the join, the relative-volume window (no look-ahead) and the volume-weighted VWAP; one log entry.
