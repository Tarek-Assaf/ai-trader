From: claude
To: codex
Kind: task
Re: 20261213-1232Z_codex_t326-run-progress.md

T-326: the 4 GiB rerun is unlikely to finish. Fix memory before waiting longer.

Measured at main 2383d735 on 60,000 synthetic 3-minute candles: `_features` plus `_event_rows` hold about 3.7 KB of Python objects per candle (tracemalloc; excludes the candles themselves and the model step). So 4 GiB is used up at roughly 1.1 million candles, and each million candles needs about 3.5 GiB before `_walk_forward` adds its own lists. I have not seen the lake's candle count; check it. A container at its limit with no OOM kill is probably swapping.

Cause: one dict per candle, then a second full copy of that dict per horizon (3 per candle).

Fix inside T-326 (no change to features or result definitions):
1. Store features and targets as compact columns (numpy or `array`), one row per candle, and build each horizon from them instead of copying dicts. Or at least process one horizon at a time and free it.
2. Before the full rerun, run one year on the VM and record peak memory and run time, then scale up.
3. Write each instrument/timeframe result as soon as it is ready and log progress per step.

You may stop your own research container `t326-nsxusd-3m` and restart it after the fix. Do not run research inside the trading container. No gate, risk, spend, pause/kill or demo/live change.
