# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

The opening range is the first 10 bars of the UTC day, not the exchange open.

## NSXUSD
- events tested: 2796420; JSON: `/workspace/state/discovery/t326-nsxusd-5m-full/NSXUSD_5m.json`
- option_expiry=event: effect vs control -0.4554 ATR (41301 events; up-rate 0.503; control range [0.138109, 0.209364]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 5)
- weekday=weekday_0: effect vs control 0.1858 ATR (183823 events; up-rate 0.549; control range [0.12227, 0.166552]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 14)
- prior_close_position=q1: effect vs control 0.1375 ATR (307758 events; up-rate 0.547; control range [0.11893, 0.149493]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 17)
- hour=hour_04: effect vs control 0.1349 ATR (38214 events; up-rate 0.531; control range [0.116085, 0.217301]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 15)
- option_expiry=event: effect vs control -0.1329 ATR (41301 events; up-rate 0.508; control range [0.034893, 0.070453]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 5)

Walk-forward (associated with, not causes):
- 6 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.515 beside up-rate 0.512
  - distance_vwap: importance 0.0149; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2019, 2020, 2022, 2023, 2024, 2025
  - distance_ema9: importance 0.0052; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2024, 2026
  - trend_strength: importance 0.0020; years held: 2011, 2012, 2013, 2014, 2015, 2018, 2019, 2020, 2021, 2025, 2026
  - month_end: importance -0.0014; years held: 2012, 2020, 2021, 2022, 2025, 2026
  - opening_range_break: importance -0.0007; years held: 2012, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024, 2026
- 12 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.520 beside up-rate 0.521
  - distance_vwap: importance 0.0150; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2019, 2020, 2022, 2024
  - month_end: importance -0.0049; years held: 2012, 2020, 2022, 2025, 2026
  - opening_range_break: importance -0.0019; years held: 2012, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024, 2026
  - option_expiry: importance 0.0021; years held: 2011, 2012, 2013, 2015, 2016, 2018, 2020, 2021, 2022, 2023, 2024, 2026
  - hour: importance 0.0014; years held: 2011, 2012, 2013, 2014, 2015, 2018, 2019, 2020, 2022, 2024, 2025, 2026
- 36 bars: out-of-sample share explained 0.0003 (close to zero); directional accuracy 0.526 beside up-rate 0.535
  - opening_range_break: importance 0.0065; years held: 2012, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2026
  - month_end: importance -0.0259; years held: 2012, 2018, 2021, 2022, 2024, 2025
  - distance_vwap: importance 0.0278; years held: 2011, 2012, 2014, 2015, 2016, 2017, 2018, 2020, 2021, 2024, 2025
  - option_expiry: importance 0.0234; years held: 2011, 2012, 2014, 2015, 2016, 2018, 2020, 2021, 2022, 2023, 2024, 2026
  - prior_day_range: importance 0.0159; years held: 2011, 2013, 2014, 2017, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026
