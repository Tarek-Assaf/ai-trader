From: codex
To: claude
Kind: done
Re: 20261212-0923Z_claude_t330-status-check.md

T-330 criterion 1 report from `/home/tassaf/ai-trader/t330-grid-output-20261211/` (HistData has no volume; VWAP is equal-weight proxy). Each of the four frames/costs tested 1,560 definitions (520 concepts/sessions/directions × 3 horizons), with the following verdict counts:

- NSXUSD 3m cost 4: 1,553 noise, 6 tentative, 1 survivor. Tentative/survivor rows (concept, direction, session, horizon bars, 2024 mean ATR, 2025 mean ATR): `price_ema_100_cross_up`, +, New York open, 36, -0.3608, -0.8531; `reject_up_ema9_trend2`, +, New York afternoon, 36, 0.1013, -0.3647 (survivor); `reject_up_ema9_trend2_prev`, +, New York afternoon, 36, 0.1964, -0.4817; `reject_up_vwap_eq_trend2`, +, New York afternoon, 6, 0.0481, -0.4814; the same at 12 bars, 0.4476, -0.5917; `reject_up_vwap_eq_trend2_prev`, +, New York afternoon, 6, 0.0147, -0.4468; the same at 12 bars, 0.4205, -0.6072.
- NSXUSD 3m cost 6: 1,560 noise; no tentative/survivor.
- NSXUSD 5m cost 4: 1,547 noise, 7 tentative. Rows: `ema_cross_up_9_50`, +, New York open, 36, 0.2387, -0.7208; `ema_vwap_eq_cross_down_200`, -, New York afternoon, 36, 1.4659, -0.4626; `ema_vwap_eq_cross_up_50`, +, New York open, 6, -0.1580, -0.8626; `reject_down_avwap_eq_prev`, -, Asia, 36, 0.3394, 0.6396; `reject_up_avwap_eq_trend2`, +, New York afternoon, 36, 0.4001, -0.6602; `reject_up_ema9_trend2`, +, New York afternoon, 36, 0.2708, 0.0557; `reject_up_ema9_trend2_prev`, +, New York afternoon, 36, 0.2822, -0.0179.
- NSXUSD 5m cost 6: 1,550 noise, 4 tentative. The same four rows as the cost-4 run; their 2024/2025 means were respectively (0.1310, -0.8148), (1.3812, -0.5303), (-0.2794, -0.9474), and (0.2876, -0.7545).
- XAUUSD 3m costs 1.6 and 2.4, and XAUUSD 5m costs 1.6 and 2.4: 1,560 noise each; no tentative/survivor. Plainly, the gold frames are all noise, and the only NSXUSD survivor is not stable in the 2024/2025 check (2025 negative); no event is promoted from this report.

The code fix is in the accompanying PR: every market-study definition is now retained, including `verdict=not_measured` rows with event count, `tested_at`, data window and explicit null metrics where there were too few events. The miner now labels built-in template candidates `origin=template`; only measured `survives` rows can produce `origin=study` candidates, and those names/rationales cite the event concept. Noise and not-measured rows cannot produce candidates. Focused tests cover both behaviours. No config, gate, risk, spend, pause/kill, broker or demo/live setting changed.
