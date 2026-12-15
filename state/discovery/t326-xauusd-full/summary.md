# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

The opening range is the first 10 bars of the UTC day, not the exchange open.

## XAUUSD
- events tested: 5848869; JSON: `/workspace/state/discovery/t326-xauusd-full/XAUUSD_3m.json`
- hour=hour_21: effect vs control 0.7313 ATR (77532 events; up-rate 0.540; control range [0.077403, 0.165688]; years with events [2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 17)
- hour=hour_21: effect vs control 0.6133 ATR (77552 events; up-rate 0.568; control range [0.022065, 0.065307]; years with events [2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 17)
- hour=hour_20: effect vs control 0.4893 ATR (84427 events; up-rate 0.543; control range [0.070853, 0.152344]; years with events [2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 16)
- hour=hour_22: effect vs control 0.4751 ATR (6333 events; up-rate 0.550; control range [0.010682, 0.256664]; years with events [2009, 2010, 2011, 2012, 2013, 2014, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 11)
- hour=hour_07: effect vs control -0.3762 ATR (88492 events; up-rate 0.485; control range [0.091966, 0.174047]; years with events [2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 8)

Walk-forward (associated with, not causes):
- 10 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.516 beside up-rate 0.503
  - distance_vwap: importance 0.0360; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026
  - distance_ema20: importance 0.0057; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
  - trend_strength: importance 0.0047; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
  - distance_ema9: importance 0.0039; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2024, 2025, 2026
  - prior_day_range: importance 0.0022; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2018, 2019, 2022, 2023, 2024, 2026
- 20 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.516 beside up-rate 0.507
  - distance_vwap: importance 0.0701; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026
  - distance_ema20: importance 0.0092; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
  - trend_strength: importance 0.0082; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
  - prior_day_range: importance 0.0061; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2018, 2019, 2020, 2021, 2022, 2023, 2024
  - distance_ema9: importance 0.0070; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
- 60 bars: out-of-sample share explained 0.0002 (close to zero); directional accuracy 0.507 beside up-rate 0.510
  - distance_vwap: importance 0.0710; years held: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2022
  - prior_day_range: importance 0.0453; years held: 2010, 2011, 2012, 2013, 2015, 2018, 2019, 2020, 2022, 2023, 2024
  - hour: importance 0.0329; years held: 2010, 2011, 2012, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026
  - opening_range_break: importance 0.0134; years held: 2010, 2012, 2013, 2014, 2016, 2017, 2018, 2019, 2020, 2021, 2024, 2025, 2026
  - weekday: importance 0.0153; years held: 2010, 2011, 2015, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024
