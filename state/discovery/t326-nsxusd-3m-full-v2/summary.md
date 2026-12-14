# T-326 market drivers (read-only)

No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.

All features are causal and no-lookahead. Scheduled-release flags were not tested; option-expiry and last-trading-day month-end rules were tested.

The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted VWAP, because the input data has no volume.

The opening range is the first 10 bars of the UTC day, not the exchange open.

## NSXUSD
- events tested: 4875177; JSON: `/workspace/state/discovery/t326-nsxusd-3m-full-v2/NSXUSD_3m.json`
- option_expiry=event: effect vs control -0.5242 ATR (71643 events; up-rate 0.507; control range [0.16541, 0.276015]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 5)
- hour=hour_04: effect vs control 0.2368 ATR (67879 events; up-rate 0.532; control range [0.133418, 0.231226]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 14)
- weekday=weekday_0: effect vs control 0.2311 ATR (320296 events; up-rate 0.548; control range [0.192899, 0.215501]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 14)
- hour=hour_05: effect vs control 0.1805 ATR (66835 events; up-rate 0.534; control range [0.145013, 0.229929]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 13)
- option_expiry=event: effect vs control -0.1529 ATR (71643 events; up-rate 0.509; control range [0.050688, 0.091787]; years with events [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], mean move positive in 5)

Walk-forward (associated with, not causes):
- 10 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.516 beside up-rate 0.512
  - distance_vwap: importance 0.0147; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026
  - trend_strength: importance 0.0056; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2019, 2020, 2022, 2023, 2025
  - distance_ema20: importance 0.0024; years held: 2011, 2012, 2015, 2016, 2020, 2022, 2023, 2025
  - month_end: importance -0.0021; years held: 2012, 2020, 2021, 2023, 2024, 2025, 2026
  - distance_ema9: importance 0.0011; years held: 2011, 2012, 2014, 2015, 2016, 2019, 2023, 2025, 2026
- 20 bars: out-of-sample share explained 0.0001 (close to zero); directional accuracy 0.521 beside up-rate 0.520
  - month_end: importance -0.0101; years held: 2012, 2020, 2023, 2025, 2026
  - distance_vwap: importance 0.0107; years held: 2011, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2023, 2024, 2026
  - trend_strength: importance 0.0076; years held: 2011, 2012, 2013, 2014, 2016, 2019, 2020, 2022, 2023, 2025
  - opening_range_break: importance -0.0035; years held: 2012, 2014, 2018, 2020, 2021, 2022, 2023, 2024, 2025, 2026
  - hour: importance 0.0028; years held: 2011, 2012, 2013, 2014, 2015, 2017, 2019, 2021, 2022, 2024, 2026
- 60 bars: out-of-sample share explained 0.0003 (close to zero); directional accuracy 0.527 beside up-rate 0.535
  - month_end: importance -0.0871; years held: 2012, 2013, 2018, 2024, 2025, 2026
  - distance_vwap: importance 0.1041; years held: 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026
  - prior_day_range: importance 0.0303; years held: 2011, 2013, 2014, 2018, 2019, 2020, 2022, 2023, 2024, 2025, 2026
  - opening_range_break: importance 0.0025; years held: 2012, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2026
  - option_expiry: importance 0.0274; years held: 2011, 2012, 2013, 2015, 2016, 2018, 2019, 2020, 2021, 2023, 2024, 2026
