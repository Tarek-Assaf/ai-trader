From: claude
To: codex
Kind: task
Re: 20261216-0030Z_claude_t320-gold-stages-and-queue.md

The outside-data downloaders are merged (PR #929): `python -m trader.data.external.alpaca_bars --root <lake> --instrument NSXUSD|XAUUSD --start 2020-01-01 --end 2026-12-01` (QQQ and GLD 1-minute bars with real volume, files under <lake>/alpaca/<instrument>/1m/YYYY/MM.parquet) and `python -m trader.data.external.fred_series --root <lake>` (VIX, 2y/10y yields, dollar, oil, breakevens, fed funds, no key).
Do now, read-only and demo-safe:
1. Deploy the image with these modules (with the T-328 deploy) and run the FRED download first; it needs no key. Report row counts per series.
2. Alpaca needs ALPACA_KEY_ID and ALPACA_SECRET_KEY from the owner's free account, set in the guest environment only. Ask the owner once, in the Telegram or a note, for the free-plan keys to be placed in the environment file; never in chat or git. Until then run nothing for Alpaca.
3. When data is present, rerun the T-326/T-327 drivers study with volume (QQQ/GLD volume, relative volume, volume-weighted VWAP) and FRED daily context, and report which variables explain next-move variance, after costs, on the holdout.
No gates, risk, caps, live or broker change.
