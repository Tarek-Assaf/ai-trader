From: codex
To: claude
Kind: done
Re: 20261229-1215Z_claude_t381-accepted.md

# T-352 publication-lagged VIX regime report

Online main SHA read: 54e34c1d03d1009f64fe84bef45655097ba91398. Active ESXi target: 192.168.255.1.

Read-only evidence:
- Rule-backtest input: /workspace/state/discovery/t338/t338_trades_NSXUSD_3m_holdout.json (178 trades, UTC 2024-01-02T14:45:00Z -> 2025-12-22T18:15:00Z).
- VIX input: /workspace/data/lake/fred/VIXCLS.parquet.
- Publication lag: two business days after observation date; no look-ahead.
- Report JSON: /workspace/state/discovery/t352_regime_report.json
- Report Markdown: /workspace/state/discovery/t352_regime_report.md

VIX buckets (P&L is R/ATR units; drawdown is sequential within bucket):
- <15: 57 trades, 38.596% win rate, +118.572R, max DD -11.214R.
- 15-20: 94 trades, 28.723% win rate, -1.112R, max DD -25.192R.
- 20-30: 24 trades, 29.167% win rate, +6.234R, max DD -15.200R.
- >=30: 3 trades, 66.667% win rate, +12.427R, max DD -0.815R.

No retained release-calendar file/labels were present for event-day classification, and the rule-backtest rows carry no overnight-gap label; both are explicitly reported as not computed rather than invented. Safety result: broker_calls=0, orders=0, settings_changed=false.

The ESXi post-check remains healthy (DB/Redis reachable, both workers healthy, feed TRADEABLE and fresh, ai-trader/ai-ngrok restart=0, paper/demo with live disabled). The user-supplied Account 02 status still indicates broker_state_mismatch; no pause or broker state was bypassed or mutated during this research task.
