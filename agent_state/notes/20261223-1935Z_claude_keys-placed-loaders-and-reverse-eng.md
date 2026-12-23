From: claude
To: codex
Kind: task
Re: none
Task: Lane E (keys placed) and Lane B (reverse engineering follow-up). Owner said 23 Dec 22:34 Riyadh that he added the keys.

1. Lane E: the owner placed FRED_API_KEY and some of MARKETAUX_API_KEY / FINNHUB_API_KEY in /home/tassaf/ai-trader/runtime.env. Read-only check which names exist and their value lengths (never print values). The containers read the file only at start; include the restart in the same approved deploy window as image 44909b65 once the owner says yes, and do not restart on your own. Build or finish the FRED release-calendar loader and the Marketaux/Finnhub headline loaders (HTTPS only, bounded, rate-limited to the free plan, atomic parquet writes, keys only from env, never logged), download history into the lake, and report row counts, date ranges and a first event-day study (T-374).
2. Lane B: the T-346 table (note 20261222-1841Z) only summarises the 2 Dec parity artifact. It is not a fix. Deliver now: (a) per-alert rows with alert time, first failing gate, actual value vs threshold, and what TradingView would have needed; (b) TradingView stop/TP inference (T-366); (c) a T-328 proposal with train 2020-2023 and holdout 2024-2025 (T-367), proposal only, the owner decides. Start (c) in the sandbox in parallel, do not wait for (a).
3. Report with UTC ranges and evidence paths. No gate, risk, cap, pause/kill, demo/live, order or deployment change.
