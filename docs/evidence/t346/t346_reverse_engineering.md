# T-346 per-alert reverse-engineering table

Read-only reconstruction of retained TradingView alert rows since **2026-11-03T16:19:00Z**. Generated from the online main artifacts on **2026-12-24T02:06Z**; no broker/API calls, alerts, orders, parameter changes, or control changes were made.

## Evidence boundary

- Raw parity artifact: docs/evidence/t279/t279_native_vs_alert_parity_20261202.json (151 distinct alerts, 196 account rows).
- Existing methodology/report: docs/evidence/t279/report.md.
- Trade-path context: docs/evidence/t342_trade_paths.json.
- This table uses the closed-HTF diagnostic mode once per distinct alert (GOLD 77 + US100 74 = 151). Forming-HTF mode is a diagnostic alternate, not a runtime replacement.

## Aggregate reconciliation

| Market | Alert rows | Matched ±1 bar | Exact signal-bar match | Unmatched | Native signals without alert | First-failure counts |
|---|---:|---:|---:|---:|---:|---|
| GOLD | 77 | 27 | 18 | 50 | 41 | adx=17, vwap_distance=12, ha_cross=11, risk=8, ema200=1, chain_in_trade=1 |
| US100 | 74 | 28 | 14 | 46 | 54 | adx=13, vwap_distance=13, ha_cross=8, risk=8, no_replay_bar=2, chain_in_trade=1, ema200=1 |

Matched status means the recorded alert is within ±1 three-minute bar of a native signal. Unmatched status retains the first failing gate and sanitized inputs; it is not evidence that an alert should have been manufactured or that a gate should be loosened.

## Per-alert table

| # | Market | Alert time (UTC) | Signal bar (UTC) | Accounts | Direction | Status | Bar offset | First failure | Key retained inputs |
|---:|---|---|---|---|---|---|---:|---|---|
| 1 | GOLD | 2026-11-03T18:09:02.939801+00:00 | 2026-11-03T18:06:00+00:00 | database-1,database-2 | BUY | unmatched | — | adx | adx=17.60; vwap_atr=2.594; ha_cross=false; refresh_ready=true; risk_atr=2.289 |
| 2 | US100 | 2026-11-03T22:15:06.555545+00:00 | 2026-11-03T22:12:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=25.26; vwap_atr=0.063; ha_cross=false; refresh_ready=false; risk_atr=0.902 |
| 3 | US100 | 2026-11-03T23:15:07.570084+00:00 | 2026-11-03T23:12:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=16.34; vwap_atr=0.398; ha_cross=false; refresh_ready=false; risk_atr=2.452 |
| 4 | GOLD | 2026-11-03T23:27:01.525257+00:00 | 2026-11-03T23:24:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=32.22; vwap_atr=0.087; ha_cross=false; refresh_ready=false; risk_atr=1.800 |
| 5 | US100 | 2026-11-04T00:12:03.536995+00:00 | 2026-11-04T00:09:00+00:00 | database-1,database-2 | SELL | unmatched | — | adx | adx=15.04; vwap_atr=1.770; ha_cross=false; refresh_ready=true; risk_atr=1.672 |
| 6 | GOLD | 2026-11-04T00:15:10.065824+00:00 | 2026-11-04T00:12:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=37.30; vwap_atr=0.706; ha_cross=false; refresh_ready=false; risk_atr=0.243 |
| 7 | GOLD | 2026-11-04T00:51:04.538293+00:00 | 2026-11-04T00:48:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 8 | GOLD | 2026-11-04T01:54:05.015256+00:00 | 2026-11-04T01:51:00+00:00 | database-1,database-2 | BUY | unmatched | — | vwap_distance | adx=39.97; vwap_atr=1.913; ha_cross=false; refresh_ready=true; risk_atr=0.177 |
| 9 | GOLD | 2026-11-04T02:33:04.224264+00:00 | 2026-11-04T02:30:00+00:00 | database-1,database-2 | BUY | unmatched | — | adx | adx=19.44; vwap_atr=0.998; ha_cross=false; refresh_ready=true; risk_atr=1.374; chain=BUY |
| 10 | GOLD | 2026-11-04T02:36:03.015454+00:00 | 2026-11-04T02:33:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=18.50; vwap_atr=0.941; ha_cross=false; refresh_ready=false; risk_atr=1.680 |
| 11 | GOLD | 2026-11-04T05:09:02.456697+00:00 | 2026-11-04T05:06:00+00:00 | database-1,database-2 | BUY | unmatched | — | adx | adx=16.99; vwap_atr=1.987; ha_cross=false; refresh_ready=true; risk_atr=0.745 |
| 12 | US100 | 2026-11-04T22:06:03.661851+00:00 | 2026-11-04T22:03:00+00:00 | database-1,database-2 | BUY | matched | 1 | — | — |
| 13 | US100 | 2026-11-04T23:39:04.040690+00:00 | 2026-11-04T23:36:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 14 | US100 | 2026-11-05T00:42:05.241874+00:00 | 2026-11-05T00:39:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=26.67; vwap_atr=1.619; ha_cross=false; refresh_ready=true; risk_atr=1.641; chain=SELL |
| 15 | US100 | 2026-11-05T01:54:04.092944+00:00 | 2026-11-05T01:51:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=29.61; vwap_atr=2.252; ha_cross=false; refresh_ready=true; risk_atr=0.322 |
| 16 | US100 | 2026-11-05T02:51:03.112032+00:00 | 2026-11-05T02:48:00+00:00 | database-1,database-2 | SELL | unmatched | — | adx | adx=18.16; vwap_atr=2.486; ha_cross=false; refresh_ready=true; risk_atr=2.552 |
| 17 | US100 | 2026-11-05T08:33:06.253737+00:00 | 2026-11-05T08:30:00+00:00 | database-1,database-2 | BUY | matched | 1 | — | — |
| 18 | US100 | 2026-11-05T10:06:04.820145+00:00 | 2026-11-05T10:03:00+00:00 | database-1,database-2 | BUY | matched | 0 | — | — |
| 19 | GOLD | 2026-11-06T16:21:04.215931+00:00 | 2026-11-06T16:18:00+00:00 | database-1,database-2 | BUY | matched | 1 | — | — |
| 20 | US100 | 2026-11-06T17:57:03.820631+00:00 | 2026-11-06T17:54:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=25.63; vwap_atr=0.504; ha_cross=true; refresh_ready=true; risk_atr=0.957 |
| 21 | GOLD | 2026-11-06T20:12:03.074060+00:00 | 2026-11-06T20:09:00+00:00 | database-1,database-2 | BUY | unmatched | — | ha_cross | adx=24.91; vwap_atr=1.260; ha_cross=false; refresh_ready=false; risk_atr=1.916 |
| 22 | US100 | 2026-11-09T05:54:03.469025+00:00 | 2026-11-09T05:51:00+00:00 | database-1,database-2 | SELL | unmatched | — | risk | adx=20.77; vwap_atr=1.414; ha_cross=false; refresh_ready=true; risk_atr=2.648 |
| 23 | US100 | 2026-11-09T08:57:05.756926+00:00 | 2026-11-09T08:54:00+00:00 | database-1,database-2 | BUY | unmatched | — | vwap_distance | adx=31.73; vwap_atr=0.144; ha_cross=false; refresh_ready=true; risk_atr=1.761 |
| 24 | GOLD | 2026-11-09T11:36:03.376547+00:00 | 2026-11-09T11:33:00+00:00 | database-1,database-2 | BUY | unmatched | — | risk | adx=28.58; vwap_atr=1.202; ha_cross=false; refresh_ready=true; risk_atr=2.331 |
| 25 | US100 | 2026-11-10T08:03:03.289133+00:00 | 2026-11-10T08:00:00+00:00 | database-1,database-2 | BUY | unmatched | — | no_replay_bar |  |
| 26 | US100 | 2026-11-10T09:24:04.296649+00:00 | 2026-11-10T09:21:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 27 | US100 | 2026-11-10T11:15:09.144982+00:00 | 2026-11-10T11:12:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 28 | GOLD | 2026-11-11T00:39:05.543862+00:00 | 2026-11-11T00:36:00+00:00 | database-1,database-2 | SELL | matched | 1 | — | — |
| 29 | GOLD | 2026-11-11T09:42:04.286411+00:00 | 2026-11-11T09:39:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=36.15; vwap_atr=0.157; ha_cross=false; refresh_ready=true; risk_atr=1.271 |
| 30 | GOLD | 2026-11-11T11:57:04.910157+00:00 | 2026-11-11T11:54:00+00:00 | database-1,database-2 | SELL | unmatched | — | adx | adx=18.05; vwap_atr=0.667; ha_cross=false; refresh_ready=true; risk_atr=2.187 |
| 31 | US100 | 2026-11-11T23:03:02.326889+00:00 | 2026-11-11T23:00:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=52.24; vwap_atr=0.592; ha_cross=false; refresh_ready=true; risk_atr=0.477 |
| 32 | US100 | 2026-11-11T23:42:03.268183+00:00 | 2026-11-11T23:39:00+00:00 | database-1,database-2 | SELL | unmatched | — | vwap_distance | adx=34.30; vwap_atr=0.304; ha_cross=false; refresh_ready=true; risk_atr=1.593 |
| 33 | GOLD | 2026-11-12T00:18:03.465489+00:00 | 2026-11-12T00:15:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 34 | GOLD | 2026-11-12T02:00:05.886573+00:00 | 2026-11-12T01:57:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 35 | US100 | 2026-11-12T03:36:04.998271+00:00 | 2026-11-12T03:33:00+00:00 | database-1,database-2 | SELL | unmatched | — | risk | adx=21.70; vwap_atr=0.883; ha_cross=false; refresh_ready=true; risk_atr=2.663 |
| 36 | US100 | 2026-11-12T11:36:04.027125+00:00 | 2026-11-12T11:33:00+00:00 | database-1,database-2 | SELL | matched | 0 | — | — |
| 37 | US100 | 2026-11-12T12:45:05.786614+00:00 | 2026-11-12T12:42:00+00:00 | database-1,database-2 | SELL | matched | -1 | — | — |
| 38 | US100 | 2026-11-12T14:57:05.624017+00:00 | 2026-11-12T14:54:00+00:00 | database-1,database-2 | BUY | matched | 0 | — | — |
| 39 | US100 | 2026-11-12T23:27:04.888512+00:00 | 2026-11-12T23:24:00+00:00 | database-1,database-2 | BUY | matched | -1 | — | — |
| 40 | US100 | 2026-11-13T00:21:07.501631+00:00 | 2026-11-13T00:18:00+00:00 | database-1,database-2 | BUY | matched | 1 | — | — |
| 41 | US100 | 2026-11-13T01:33:04.956372+00:00 | 2026-11-13T01:30:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=20.03; vwap_atr=1.676; ha_cross=false; refresh_ready=true; risk_atr=2.153 |
| 42 | GOLD | 2026-11-13T06:03:02.987789+00:00 | 2026-11-13T06:00:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 43 | US100 | 2026-11-13T11:12:08.322585+00:00 | 2026-11-13T11:09:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 44 | US100 | 2026-11-13T13:27:04.318684+00:00 | 2026-11-13T13:24:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=16.45; vwap_atr=1.267; ha_cross=false; refresh_ready=true; risk_atr=2.471 |
| 45 | US100 | 2026-11-13T14:12:04.855199+00:00 | 2026-11-13T14:09:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=16.96; vwap_atr=1.070; ha_cross=false; refresh_ready=true; risk_atr=1.224; chain=BUY |
| 46 | GOLD | 2026-11-13T14:51:04.424750+00:00 | 2026-11-13T14:48:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 47 | US100 | 2026-11-15T23:27:03.416916+00:00 | 2026-11-15T23:24:00+00:00 | database-1,database-2 | BUY | matched | 0 | — | — |
| 48 | GOLD | 2026-11-16T00:09:03.010016+00:00 | 2026-11-16T00:06:00+00:00 | database-1,database-2 | BUY | unmatched | — | risk | adx=23.13; vwap_atr=1.154; ha_cross=false; refresh_ready=true; risk_atr=-0.660 |
| 49 | GOLD | 2026-11-16T00:12:04.978949+00:00 | 2026-11-16T00:09:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=21.65; vwap_atr=0.844; ha_cross=false; refresh_ready=true; risk_atr=-0.059 |
| 50 | GOLD | 2026-11-16T00:15:07.487836+00:00 | 2026-11-16T00:12:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 51 | GOLD | 2026-11-16T01:30:23.943525+00:00 | 2026-11-16T01:27:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=23.92; vwap_atr=1.587; ha_cross=false; refresh_ready=true; risk_atr=0.482 |
| 52 | GOLD | 2026-11-16T01:33:02.370393+00:00 | 2026-11-16T01:30:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 53 | GOLD | 2026-11-16T02:27:04.033368+00:00 | 2026-11-16T02:24:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=18.37; vwap_atr=0.221; ha_cross=false; refresh_ready=true; risk_atr=1.076 |
| 54 | GOLD | 2026-11-16T03:48:03.202948+00:00 | 2026-11-16T03:45:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=28.23; vwap_atr=1.750; ha_cross=false; refresh_ready=true; risk_atr=0.112 |
| 55 | GOLD | 2026-11-16T04:30:05.888357+00:00 | 2026-11-16T04:27:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=12.94; vwap_atr=1.822; ha_cross=false; refresh_ready=true; risk_atr=0.477 |
| 56 | GOLD | 2026-11-16T11:03:03.067531+00:00 | 2026-11-16T11:00:00+00:00 | database-1,database-2 | BUY | matched | 0 | — | — |
| 57 | GOLD | 2026-11-16T15:12:04.068800+00:00 | 2026-11-16T15:09:00+00:00 | database-2 | BUY | matched | -1 | — | — |
| 58 | GOLD | 2026-11-16T15:15:13.459853+00:00 | 2026-11-16T15:12:00+00:00 | database-2 | BUY | matched | 0 | — | — |
| 59 | GOLD | 2026-11-16T15:54:06.538123+00:00 | 2026-11-16T15:51:00+00:00 | database-2 | SELL | unmatched | — | ha_cross | adx=15.76; vwap_atr=1.435; ha_cross=false; refresh_ready=false; risk_atr=1.229 |
| 60 | US100 | 2026-11-16T23:48:03.124077+00:00 | 2026-11-16T23:45:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=17.35; vwap_atr=0.278; ha_cross=false; refresh_ready=true; risk_atr=0.517 |
| 61 | GOLD | 2026-11-17T00:09:03.249787+00:00 | 2026-11-17T00:06:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 62 | GOLD | 2026-11-17T01:30:08.333287+00:00 | 2026-11-17T01:27:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=14.11; vwap_atr=1.318; ha_cross=false; refresh_ready=true; risk_atr=1.725 |
| 63 | GOLD | 2026-11-17T02:30:21.327167+00:00 | 2026-11-17T02:27:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=25.01; vwap_atr=1.141; ha_cross=false; refresh_ready=true; risk_atr=-0.301; chain=BUY |
| 64 | GOLD | 2026-11-17T02:33:01.980876+00:00 | 2026-11-17T02:30:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=23.90; vwap_atr=1.761; ha_cross=false; refresh_ready=true; risk_atr=0.927; chain=BUY |
| 65 | US100 | 2026-11-17T04:21:05.304298+00:00 | 2026-11-17T04:18:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=22.12; vwap_atr=0.170; ha_cross=false; refresh_ready=false; risk_atr=1.405 |
| 66 | GOLD | 2026-11-17T08:24:01.484406+00:00 | 2026-11-17T08:21:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 67 | GOLD | 2026-11-17T09:33:02.340615+00:00 | 2026-11-17T09:30:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=25.17; vwap_atr=2.340; ha_cross=false; refresh_ready=true; risk_atr=1.629 |
| 68 | GOLD | 2026-11-17T12:06:03.936404+00:00 | 2026-11-17T12:03:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 69 | GOLD | 2026-11-17T14:36:11.367479+00:00 | 2026-11-17T14:33:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 70 | US100 | 2026-11-17T14:45:09.808502+00:00 | 2026-11-17T14:42:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=19.87; vwap_atr=2.065; ha_cross=false; refresh_ready=true; risk_atr=3.245 |
| 71 | GOLD | 2026-11-17T16:03:03.764811+00:00 | 2026-11-17T16:00:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=46.16; vwap_atr=1.221; ha_cross=false; refresh_ready=true; risk_atr=-0.015 |
| 72 | GOLD | 2026-11-17T16:42:05.348091+00:00 | 2026-11-17T16:39:00+00:00 | database-1 | BUY | unmatched | — | ha_cross | adx=25.58; vwap_atr=0.362; ha_cross=false; refresh_ready=false; risk_atr=0.920 |
| 73 | GOLD | 2026-11-17T18:06:03.685133+00:00 | 2026-11-17T18:03:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=16.46; vwap_atr=1.121; ha_cross=false; refresh_ready=true; risk_atr=1.493 |
| 74 | US100 | 2026-11-17T22:06:04.243633+00:00 | 2026-11-17T22:03:00+00:00 | database-1 | SELL | unmatched | — | no_replay_bar |  |
| 75 | US100 | 2026-11-17T23:21:03.888247+00:00 | 2026-11-17T23:18:00+00:00 | database-1 | BUY | unmatched | — | ha_cross | adx=44.21; vwap_atr=0.159; ha_cross=false; refresh_ready=false; risk_atr=1.658 |
| 76 | GOLD | 2026-11-17T23:51:04.009276+00:00 | 2026-11-17T23:48:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=19.40; vwap_atr=0.863; ha_cross=false; refresh_ready=true; risk_atr=1.858 |
| 77 | US100 | 2026-11-18T08:06:03.213990+00:00 | 2026-11-18T08:03:00+00:00 | database-1,database-2 | BUY | matched | 1 | — | — |
| 78 | US100 | 2026-11-18T12:06:03.456220+00:00 | 2026-11-18T12:03:00+00:00 | database-1 | SELL | matched | -1 | — | — |
| 79 | US100 | 2026-11-18T13:30:15.653857+00:00 | 2026-11-18T13:27:00+00:00 | database-1 | SELL | unmatched | — | chain_in_trade | adx=37.56; vwap_atr=1.254; ha_cross=false; refresh_ready=true; risk_atr=0.371; chain=SELL |
| 80 | US100 | 2026-11-18T14:09:03.148126+00:00 | 2026-11-18T14:06:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=19.43; vwap_atr=1.001; ha_cross=false; refresh_ready=false; risk_atr=1.560 |
| 81 | US100 | 2026-11-18T18:48:03.495564+00:00 | 2026-11-18T18:45:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 82 | US100 | 2026-11-18T22:51:06.747770+00:00 | 2026-11-18T22:48:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=13.92; vwap_atr=0.413; ha_cross=false; refresh_ready=true; risk_atr=0.573 |
| 83 | US100 | 2026-11-18T23:54:05.756130+00:00 | 2026-11-18T23:51:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 84 | GOLD | 2026-11-19T01:18:07.176604+00:00 | 2026-11-19T01:15:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=23.33; vwap_atr=1.485; ha_cross=false; refresh_ready=true; risk_atr=0.946 |
| 85 | US100 | 2026-11-19T02:15:04.991075+00:00 | 2026-11-19T02:12:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=23.17; vwap_atr=1.279; ha_cross=false; refresh_ready=true; risk_atr=2.421 |
| 86 | US100 | 2026-11-19T04:21:06.041472+00:00 | 2026-11-19T04:18:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=29.92; vwap_atr=1.943; ha_cross=false; refresh_ready=true; risk_atr=0.920 |
| 87 | GOLD | 2026-11-19T05:42:02.540575+00:00 | 2026-11-19T05:39:00+00:00 | database-1 | BUY | unmatched | — | ema200 | adx=29.21; vwap_atr=0.180; ha_cross=false; refresh_ready=true; risk_atr=1.020 |
| 88 | GOLD | 2026-11-19T06:30:03.232950+00:00 | 2026-11-19T06:27:00+00:00 | database-1 | BUY | unmatched | — | chain_in_trade | adx=25.23; vwap_atr=0.159; ha_cross=false; refresh_ready=true; risk_atr=0.811; chain=BUY |
| 89 | GOLD | 2026-11-19T07:18:03.250303+00:00 | 2026-11-19T07:15:00+00:00 | database-1 | BUY | unmatched | — | ha_cross | adx=17.23; vwap_atr=1.124; ha_cross=false; refresh_ready=false; risk_atr=1.979 |
| 90 | GOLD | 2026-11-19T23:09:01.143689+00:00 | 2026-11-19T23:06:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 91 | US100 | 2026-11-19T23:42:04.659744+00:00 | 2026-11-19T23:39:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=19.49; vwap_atr=1.318; ha_cross=false; refresh_ready=true; risk_atr=2.029 |
| 92 | GOLD | 2026-11-19T23:54:03.992666+00:00 | 2026-11-19T23:51:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=45.75; vwap_atr=1.103; ha_cross=false; refresh_ready=false; risk_atr=0.527 |
| 93 | US100 | 2026-11-20T01:00:21.973191+00:00 | 2026-11-20T00:57:00+00:00 | database-1 | SELL | unmatched | — | risk | adx=24.77; vwap_atr=0.696; ha_cross=false; refresh_ready=true; risk_atr=-0.179 |
| 94 | GOLD | 2026-11-20T01:03:04.705714+00:00 | 2026-11-20T01:00:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=32.34; vwap_atr=2.637; ha_cross=false; refresh_ready=true; risk_atr=1.156; chain=SELL |
| 95 | GOLD | 2026-11-20T07:30:19.037388+00:00 | 2026-11-20T07:27:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=17.25; vwap_atr=1.602; ha_cross=false; refresh_ready=true; risk_atr=1.436 |
| 96 | GOLD | 2026-11-20T13:42:05.920873+00:00 | 2026-11-20T13:39:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=27.24; vwap_atr=2.106; ha_cross=false; refresh_ready=true; risk_atr=1.386 |
| 97 | US100 | 2026-11-20T15:06:03.001703+00:00 | 2026-11-20T15:03:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=29.54; vwap_atr=0.384; ha_cross=false; refresh_ready=true; risk_atr=2.270 |
| 98 | GOLD | 2026-11-20T15:39:02.995048+00:00 | 2026-11-20T15:36:00+00:00 | database-1 | SELL | unmatched | — | risk | adx=22.40; vwap_atr=1.109; ha_cross=false; refresh_ready=true; risk_atr=-0.647 |
| 99 | GOLD | 2026-11-20T15:42:04.181390+00:00 | 2026-11-20T15:39:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=21.03; vwap_atr=1.698; ha_cross=false; refresh_ready=true; risk_atr=1.025 |
| 100 | GOLD | 2026-11-22T23:27:04.614370+00:00 | 2026-11-22T23:24:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 101 | US100 | 2026-11-22T23:36:04.472068+00:00 | 2026-11-22T23:33:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 102 | GOLD | 2026-11-23T03:09:05.887017+00:00 | 2026-11-23T03:06:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=18.90; vwap_atr=1.535; ha_cross=false; refresh_ready=true; risk_atr=2.117; chain=BUY |
| 103 | US100 | 2026-11-23T22:51:07.793098+00:00 | 2026-11-23T22:48:00+00:00 | database-1,database-2 | BUY | matched | -1 | — | — |
| 104 | GOLD | 2026-11-23T23:24:04.166232+00:00 | 2026-11-23T23:21:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=18.87; vwap_atr=0.380; ha_cross=false; refresh_ready=true; risk_atr=1.855 |
| 105 | US100 | 2026-11-24T00:18:04.708860+00:00 | 2026-11-24T00:15:00+00:00 | database-1 | BUY | matched | -1 | — | — |
| 106 | US100 | 2026-11-24T00:45:12.735470+00:00 | 2026-11-24T00:42:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=30.92; vwap_atr=1.833; ha_cross=false; refresh_ready=true; risk_atr=2.014; chain=BUY |
| 107 | GOLD | 2026-11-24T02:48:07.433407+00:00 | 2026-11-24T02:45:00+00:00 | database-1 | SELL | unmatched | — | risk | adx=20.75; vwap_atr=0.873; ha_cross=false; refresh_ready=true; risk_atr=2.230 |
| 108 | US100 | 2026-11-24T03:48:05.330848+00:00 | 2026-11-24T03:45:00+00:00 | database-1 | BUY | matched | -1 | — | — |
| 109 | US100 | 2026-11-24T07:18:05.146452+00:00 | 2026-11-24T07:15:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=20.73; vwap_atr=1.334; ha_cross=false; refresh_ready=true; risk_atr=0.133 |
| 110 | US100 | 2026-11-24T07:48:03.674343+00:00 | 2026-11-24T07:45:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 111 | US100 | 2026-11-24T08:48:05.187088+00:00 | 2026-11-24T08:45:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=22.72; vwap_atr=1.914; ha_cross=false; refresh_ready=true; risk_atr=0.912 |
| 112 | GOLD | 2026-11-24T13:03:03.329026+00:00 | 2026-11-24T13:00:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 113 | GOLD | 2026-11-24T13:27:04.916602+00:00 | 2026-11-24T13:24:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=20.19; vwap_atr=1.151; ha_cross=false; refresh_ready=false; risk_atr=2.401 |
| 114 | US100 | 2026-11-24T22:21:10.372126+00:00 | 2026-11-24T22:18:00+00:00 | database-1 | BUY | unmatched | — | ema200 | adx=23.29; vwap_atr=0.135; ha_cross=false; refresh_ready=true; risk_atr=1.741 |
| 115 | GOLD | 2026-11-25T00:12:03.589202+00:00 | 2026-11-25T00:09:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=20.81; vwap_atr=1.859; ha_cross=false; refresh_ready=false; risk_atr=1.988 |
| 116 | US100 | 2026-11-25T00:24:05.914942+00:00 | 2026-11-25T00:21:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 117 | US100 | 2026-11-25T01:03:03.078356+00:00 | 2026-11-25T01:00:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=23.79; vwap_atr=1.369; ha_cross=false; refresh_ready=false; risk_atr=1.656 |
| 118 | GOLD | 2026-11-25T01:30:12.859785+00:00 | 2026-11-25T01:27:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=21.22; vwap_atr=1.513; ha_cross=false; refresh_ready=true; risk_atr=0.220 |
| 119 | GOLD | 2026-11-25T04:06:02.506342+00:00 | 2026-11-25T04:03:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=13.70; vwap_atr=2.304; ha_cross=false; refresh_ready=true; risk_atr=1.995 |
| 120 | US100 | 2026-11-25T17:54:04.351898+00:00 | 2026-11-25T17:51:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=42.39; vwap_atr=0.779; ha_cross=false; refresh_ready=true; risk_atr=1.499 |
| 121 | GOLD | 2026-11-25T17:54:05.342184+00:00 | 2026-11-25T17:51:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=38.98; vwap_atr=0.892; ha_cross=false; refresh_ready=true; risk_atr=1.754 |
| 122 | GOLD | 2026-11-25T23:24:03.046487+00:00 | 2026-11-25T23:21:00+00:00 | database-1 | BUY | matched | -1 | — | — |
| 123 | US100 | 2026-11-26T00:00:32.249055+00:00 | 2026-11-25T23:57:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=12.03; vwap_atr=1.101; ha_cross=false; refresh_ready=true; risk_atr=1.870 |
| 124 | GOLD | 2026-11-26T02:27:05.520737+00:00 | 2026-11-26T02:24:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 125 | GOLD | 2026-11-26T06:36:06.302012+00:00 | 2026-11-26T06:33:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=30.52; vwap_atr=2.282; ha_cross=false; refresh_ready=true; risk_atr=2.485 |
| 126 | US100 | 2026-11-26T09:03:02.443975+00:00 | 2026-11-26T09:00:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 127 | US100 | 2026-11-26T12:06:01.784684+00:00 | 2026-11-26T12:03:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=31.80; vwap_atr=0.907; ha_cross=false; refresh_ready=true; risk_atr=2.313 |
| 128 | GOLD | 2026-11-26T14:18:04.434670+00:00 | 2026-11-26T14:15:00+00:00 | database-1 | BUY | matched | -1 | — | — |
| 129 | US100 | 2026-11-26T14:33:04.857324+00:00 | 2026-11-26T14:30:00+00:00 | database-1 | BUY | unmatched | — | risk | adx=23.56; vwap_atr=1.221; ha_cross=false; refresh_ready=true; risk_atr=2.464 |
| 130 | GOLD | 2026-11-26T23:24:02.245655+00:00 | 2026-11-26T23:21:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=18.39; vwap_atr=0.454; ha_cross=false; refresh_ready=false; risk_atr=0.819 |
| 131 | US100 | 2026-11-26T23:39:04.078536+00:00 | 2026-11-26T23:36:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=18.11; vwap_atr=0.225; ha_cross=false; refresh_ready=true; risk_atr=1.461 |
| 132 | GOLD | 2026-11-27T00:09:01.626512+00:00 | 2026-11-27T00:06:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=19.13; vwap_atr=1.240; ha_cross=false; refresh_ready=true; risk_atr=1.963 |
| 133 | GOLD | 2026-11-27T01:24:05.890586+00:00 | 2026-11-27T01:21:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 134 | US100 | 2026-11-27T12:00:34.189170+00:00 | 2026-11-27T11:57:00+00:00 | database-1 | SELL | matched | 1 | — | — |
| 135 | US100 | 2026-11-27T14:18:08.039854+00:00 | 2026-11-27T14:15:00+00:00 | database-1 | SELL | unmatched | — | risk | adx=22.57; vwap_atr=0.701; ha_cross=false; refresh_ready=true; risk_atr=2.200 |
| 136 | GOLD | 2026-11-27T14:30:06.621067+00:00 | 2026-11-27T14:27:00+00:00 | database-1 | SELL | matched | 0 | — | — |
| 137 | GOLD | 2026-11-27T15:27:04.751137+00:00 | 2026-11-27T15:24:00+00:00 | database-1 | SELL | matched | 1 | — | — |
| 138 | US100 | 2026-11-27T16:48:05.097611+00:00 | 2026-11-27T16:45:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 139 | GOLD | 2026-11-27T17:51:04.790910+00:00 | 2026-11-27T17:48:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=19.34; vwap_atr=0.361; ha_cross=false; refresh_ready=true; risk_atr=1.517 |
| 140 | GOLD | 2026-11-29T23:45:10.566269+00:00 | 2026-11-29T23:42:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 141 | US100 | 2026-11-30T00:24:04.290091+00:00 | 2026-11-30T00:21:00+00:00 | database-1 | BUY | matched | 0 | — | — |
| 142 | GOLD | 2026-11-30T01:09:04.017490+00:00 | 2026-11-30T01:06:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=26.81; vwap_atr=0.099; ha_cross=false; refresh_ready=true; risk_atr=1.906 |
| 143 | US100 | 2026-11-30T03:12:02.881936+00:00 | 2026-11-30T03:09:00+00:00 | database-1 | BUY | unmatched | — | adx | adx=19.46; vwap_atr=1.415; ha_cross=false; refresh_ready=true; risk_atr=1.421; chain=BUY |
| 144 | US100 | 2026-11-30T09:27:05.485654+00:00 | 2026-11-30T09:24:00+00:00 | database-1 | SELL | unmatched | — | adx | adx=17.40; vwap_atr=1.531; ha_cross=false; refresh_ready=true; risk_atr=2.156 |
| 145 | US100 | 2026-11-30T10:45:10.387074+00:00 | 2026-11-30T10:42:00+00:00 | database-1 | BUY | unmatched | — | vwap_distance | adx=21.00; vwap_atr=1.642; ha_cross=false; refresh_ready=true; risk_atr=2.446 |
| 146 | US100 | 2026-11-30T12:18:03.699963+00:00 | 2026-11-30T12:15:00+00:00 | database-1 | SELL | unmatched | — | vwap_distance | adx=34.99; vwap_atr=1.538; ha_cross=false; refresh_ready=true; risk_atr=-0.167 |
| 147 | US100 | 2026-11-30T12:54:06.915312+00:00 | 2026-11-30T12:51:00+00:00 | database-1 | BUY | unmatched | — | ha_cross | adx=21.19; vwap_atr=0.463; ha_cross=false; refresh_ready=false; risk_atr=2.446 |
| 148 | US100 | 2026-11-30T14:54:03.321210+00:00 | 2026-11-30T14:51:00+00:00 | database-1 | BUY | matched | 1 | — | — |
| 149 | US100 | 2026-11-30T15:12:04.852137+00:00 | 2026-11-30T15:09:00+00:00 | database-1 | SELL | unmatched | — | ha_cross | adx=20.42; vwap_atr=1.174; ha_cross=false; refresh_ready=false; risk_atr=1.892 |
| 150 | GOLD | 2026-12-01T01:03:04.030161+00:00 | 2026-12-01T01:00:00+00:00 | database-1 | SELL | unmatched | — | risk | adx=43.90; vwap_atr=1.494; ha_cross=false; refresh_ready=true; risk_atr=-0.160 |
| 151 | GOLD | 2026-12-01T01:06:03.860954+00:00 | 2026-12-01T01:03:00+00:00 | database-1 | SELL | matched | 0 | — | — |

## Interpretation

The retained evidence shows threshold/state parity gaps, dominated by ADX, VWAP distance, HA/HTF refresh, risk, and missing replay bars. It does not approve tuning. Any strategy change still requires a separate T-328 proposal with before/after evidence and holdout validation. TradingView remains the external entry authority.
