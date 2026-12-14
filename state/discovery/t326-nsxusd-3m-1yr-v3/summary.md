# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

The opening range is the first 10 bars of the UTC day, not the exchange open.

## NSXUSD
- events tested: 33453; JSON: `/workspace/state/discovery/t326-nsxusd-3m-1yr-v3/NSXUSD_3m.json`
- weekday=weekday_6: effect vs control 2.5850 ATR (14 events; up-rate 0.786; control range [-4.525583, 3.600471]; years with events [2010], mean move positive in 1)
- month_end=event: effect vs control -2.4202 ATR (393 events; up-rate 0.316; control range [-0.444186, 0.657833]; years with events [2010], mean move positive in 0)
- weekday=weekday_2: effect vs control 1.6526 ATR (2419 events; up-rate 0.603; control range [-0.131293, 0.292558]; years with events [2010], mean move positive in 1)
- hour=hour_16: effect vs control 1.3165 ATR (616 events; up-rate 0.670; control range [-0.327393, 0.509513]; years with events [2010], mean move positive in 1)
- hour=hour_19: effect vs control -1.2892 ATR (551 events; up-rate 0.485; control range [-0.012443, 0.504213]; years with events [2010], mean move positive in 0)

Walk-forward (associated with, not causes):
- 10 bars: not enough years for a walk-forward test
- 20 bars: not enough years for a walk-forward test
- 60 bars: not enough years for a walk-forward test
