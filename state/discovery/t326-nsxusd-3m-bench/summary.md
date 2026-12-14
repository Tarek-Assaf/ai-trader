# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

## NSXUSD
- events tested: 33453; JSON: `/workspace/state/discovery/t326-nsxusd-3m-bench/NSXUSD_3m.json`
- weekday=weekday_6: effect vs control 2.5850 ATR (14 events)
- month_end=event: effect vs control -2.4202 ATR (393 events)
- weekday=weekday_2: effect vs control 1.6526 ATR (2419 events)
- hour=hour_16: effect vs control 1.3165 ATR (616 events)
- hour=hour_19: effect vs control -1.2892 ATR (551 events)
