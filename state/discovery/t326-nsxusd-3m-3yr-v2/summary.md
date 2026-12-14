# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

The opening range is the first 10 bars of the UTC day, not the exchange open.

## NSXUSD
- events tested: 614724; JSON: `/workspace/state/discovery/t326-nsxusd-3m-3yr-v2/NSXUSD_3m.json`
- month_end=event: effect vs control 1.0787 ATR (8438 events; up-rate 0.543; control range [-66.921182, 53.060768]; years with events [2010, 2011, 2012], mean move positive in 2)
- option_expiry=event: effect vs control -0.8550 ATR (9274 events; up-rate 0.478; control range [-67.142364, 53.060768]; years with events [2010, 2011, 2012], mean move positive in 0)
- hour=hour_06: effect vs control 0.7229 ATR (7411 events; up-rate 0.539; control range [-67.849365, 56.648332]; years with events [2010, 2011, 2012], mean move positive in 2)
- hour=hour_05: effect vs control 0.5930 ATR (6935 events; up-rate 0.533; control range [-67.171926, 50.421207]; years with events [2010, 2011, 2012], mean move positive in 3)
- hour=hour_07: effect vs control 0.5030 ATR (8863 events; up-rate 0.518; control range [-66.921182, 58.026096]; years with events [2010, 2011, 2012], mean move positive in 3)

Walk-forward (associated with, not causes):
- 10 bars: out-of-sample share explained 0.0000 (close to zero); directional accuracy 0.509 beside up-rate 0.493
  - distance_vwap: importance 0.0526; years held: 2011, 2012
  - trend_strength: importance 0.0366; years held: 2011, 2012
  - distance_ema20: importance 0.0212; years held: 2011, 2012
  - month_end: importance -0.0159; years held: 2012
  - distance_ema9: importance 0.0092; years held: 2011, 2012
- 20 bars: out-of-sample share explained 0.0000 (close to zero); directional accuracy 0.507 beside up-rate 0.503
  - month_end: importance -0.0742; years held: 2012
  - trend_strength: importance 0.0499; years held: 2011, 2012
  - opening_range_break: importance -0.0330; years held: 2012
  - distance_vwap: importance 0.0184; years held: 2011, 2012
  - prior_close_position: importance -0.0154; years held: none
- 60 bars: out-of-sample share explained 0.0000 (close to zero); directional accuracy 0.497 beside up-rate 0.516
  - month_end: importance -0.6925; years held: 2012
  - distance_vwap: importance 0.3629; years held: 2011, 2012
  - prior_day_range: importance 0.2035; years held: 2011
  - distance_ema9: importance 0.1754; years held: 2011, 2012
  - opening_range_break: importance -0.1348; years held: 2012
