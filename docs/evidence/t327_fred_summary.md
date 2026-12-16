# T-327 market drivers with daily FRED context

Research-only; no broker, order, gate, risk, spend, pause/kill or demo/live setting changed.

Daily values are joined only after the conservative publication lag and may be revised.

## NSXUSD
- JSON: `/workspace/state/discovery/t327_fred/NSXUSD_5m.json`
- events tested on the comparable rows: 2796420
- features: session, hour, weekday, overnight_gap, prior_day_range, prior_close_position, realized_volatility, distance_vwap, distance_ema9, distance_ema20, trend_strength, time_since_high, time_since_low, opening_range_break, previous_move_size, scheduled_release_proxy, option_expiry, month_end, fred_NASDAQ100, fred_VIXCLS, fred_DGS2, fred_DGS10, fred_DTWEXBGS, fred_DCOILWTICO, fred_T10YIE, fred_DFF
- FRED row counts:
  - NASDAQ100: 10320 rows; 974951 usable candle rows
  - VIXCLS: 9338 rows; 974951 usable candle rows
  - DGS2: 12630 rows; 974951 usable candle rows
  - DGS10: 16222 rows; 974951 usable candle rows
  - DTWEXBGS: 5250 rows; 974951 usable candle rows
  - DCOILWTICO: 9561 rows; 974951 usable candle rows
  - T10YIE: 5992 rows; 974951 usable candle rows
  - DFF: 26465 rows; 974951 usable candle rows

## XAUUSD
- JSON: `/workspace/state/discovery/t327_fred/XAUUSD_5m.json`
- events tested on the comparable rows: 3422556
- features: session, hour, weekday, overnight_gap, prior_day_range, prior_close_position, realized_volatility, distance_vwap, distance_ema9, distance_ema20, trend_strength, time_since_high, time_since_low, opening_range_break, previous_move_size, scheduled_release_proxy, option_expiry, month_end, fred_NASDAQ100, fred_VIXCLS, fred_DGS2, fred_DGS10, fred_DTWEXBGS, fred_DCOILWTICO, fred_T10YIE, fred_DFF
- FRED row counts:
  - NASDAQ100: 10320 rows; 1188948 usable candle rows
  - VIXCLS: 9338 rows; 1188948 usable candle rows
  - DGS2: 12630 rows; 1188948 usable candle rows
  - DGS10: 16222 rows; 1188948 usable candle rows
  - DTWEXBGS: 5250 rows; 1188948 usable candle rows
  - DCOILWTICO: 9561 rows; 1188948 usable candle rows
  - T10YIE: 5992 rows; 1188948 usable candle rows
  - DFF: 26465 rows; 1188948 usable candle rows
