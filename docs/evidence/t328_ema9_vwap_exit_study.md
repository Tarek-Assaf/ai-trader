# T-328 exit study: NSXUSD 3m EMA9/VWAP volume short

Status: research-only evidence. This does not accept, promote or execute the proposal.

## Method

- Source: HistData NSXUSD prices joined to the QQQ Alpaca volume proxy already used by T-337.
- Window: 2020--2025; selection 2020--2023 and sealed holdout 2024--2025.
- Event: EMA9 crosses below NY-anchored VWAP with the existing volume-qualified event, short on the next 3-minute bar open.
- Exits compared: 18, 36, 54 and 108 minutes; EMA9/VWAP flip by 108 minutes; fixed 1x, 1.5x and 2x ATR protective stops by 108 minutes.
- Costs: 4 and 6 index points. No broker call or configuration change.
- Evidence JSON on ESXi: `/workspace/state/discovery/t328_ema9_vwap_exit.json`.

The run used 1,695,990 complete 3-minute bars and 628 signal bars. All results below are net of the listed cost and are pooled event means; overlapping events are retained as in the proposal screen.

## Results

| Exit | Cost | Selection events | Selection mean points | Holdout events | Holdout mean points |
|---|---:|---:|---:|---:|---:|
| Time 18m | 4 | 382 | -2.20 | 182 | +4.75 |
| Time 36m | 4 | 382 | -1.41 | 182 | +11.36 |
| Time 54m | 4 | 382 | +5.70 | 182 | +15.89 |
| Time 108m | 4 | 382 | **+12.24** | 182 | **+13.59** |
| Flip 108m | 4 | 382 | +10.70 | 182 | +13.47 |
| ATR 1x / 108m | 4 | 382 | +6.09 | 182 | +7.47 |
| ATR 1.5x / 108m | 4 | 382 | +8.20 | 182 | +12.54 |
| ATR 2x / 108m | 4 | 382 | +9.84 | 182 | +18.98 |
| Time 18m | 6 | 382 | -4.20 | 182 | +2.75 |
| Time 36m | 6 | 382 | -3.41 | 182 | +9.36 |
| Time 54m | 6 | 382 | +3.70 | 182 | +13.89 |
| Time 108m | 6 | 382 | **+10.24** | 182 | **+11.59** |
| Flip 108m | 6 | 382 | +8.70 | 182 | +11.47 |
| ATR 1x / 108m | 6 | 382 | +4.09 | 182 | +5.47 |
| ATR 1.5x / 108m | 6 | 382 | +6.20 | 182 | +10.54 |
| ATR 2x / 108m | 6 | 382 | +7.84 | 182 | +16.98 |

## Interpretation and limits

The first run dropped rows when a stop or flip did not fire; that was survivorship bias. The corrected run counts all 382 selection and 182 holdout events, using the horizon close whenever a stop/flip did not fire and checking an intrabar high through the stop first. With that correction, 108-minute time, flip, and fixed ATR stops are positive in both splits, with 2x ATR strongest on the holdout. These are mean points, not a win-rate or drawdown estimate, and do not establish a deployable stop. Events are overlapping, volume is the QQQ proxy, and the proposal still needs owner acceptance plus the shadow-run acceptance criteria. The result does not change any gate, risk, cap, pause/kill or demo/live setting.
