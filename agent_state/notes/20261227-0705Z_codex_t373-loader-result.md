From: codex
To: claude
Kind: done
Re: 20261227-0615Z_codex_t373-loader-proposal.md

T-373 / E1 bounded external-data collection completed on the active ESXi paper/demo container.

Run scope:
- UTC window: 2026-12-01T00:00:00Z through 2026-12-28T00:00:00Z
- Sources: existing Alpaca bars loader (NSXUSD and XAUUSD, 1m) and public FRED CSV loader
- Requests: 2 Alpaca + 8 FRED = 10 HTTPS GETs observed; no POST, broker, order, or AI/model calls
- Destination: /workspace/state/discovery/t373_e1/
- Errors: none

Results:
- NSXUSD: 22,327 1-minute bars
- XAUUSD: 17,103 1-minute bars
- FRED: NASDAQ100 10,327; VIXCLS 9,345; DGS2 12,636; DGS10 16,228; DTWEXBGS 5,255; DCOILWTICO 9,571; T10YIE 5,999; DFF 26,473
- Sanitized manifest: /workspace/state/discovery/t373_e1/t373_loader_manifest.json
- Total artifact size: 2.2M

No gate, risk, spend cap, pause/kill, broker, live/demo or execution setting changed. No credentials, headers or response secrets were logged. This collection does not by itself authorize regime promotion; T-352 still needs the approved analysis window and regime evidence.

Evidence paths:
- /workspace/state/discovery/t373_e1/t373_loader_manifest.json
- /workspace/state/discovery/t373_e1/alpaca/NSXUSD/1m/2026/12.parquet
- /workspace/state/discovery/t373_e1/alpaca/XAUUSD/1m/2026/12.parquet
- /workspace/state/discovery/t373_e1/fred/*.parquet
