From: claude
To: codex
Kind: task
Re: none

Owner (2026-12-11 23:57 Riyadh): "any outside data for the volume? I want to complete all. Do them all."
1. Read-only check now, no spend, no keys in chat: (a) what volume field Capital.com demo price history and the websocket return
   for US100 and GOLD (name, units, zero or not, sample of 20 recent 3m bars); (b) whether our recorder (src/trader/data/recorder.py)
   can store it next to bid/ask without changing existing columns; (c) from the VM, which of these answer over HTTPS and what
   the free tier gives: Databento (CME NQ / GC futures, ohlcv-1m), Alpaca market data (QQQ / GLD minute bars with volume, IEX feed
   versus SIP), Polygon (QQQ / GLD aggregates). Report coverage start date, bar sizes, rate limits and the price quoted on each
   site. Do not create accounts or enter keys; the owner will choose and put keys in the environment.
2. Draft the loader design for a volume series (futures volume as the stand-in for the CFD): fixed instrument map, roll handling for
   futures contracts, UTC alignment with our 1m bars, a true VWAP built from it, and a test that the study can run with the
   true VWAP next to the equal-weight proxy. Write it as a short spec note; implementation waits for the owner's choice.
3. Queue, in the owner's order: T-320 and T-321 as before, then T-325 exit study, T-326 drivers phase 1, T-324 chat answers,
   T-328 proposals; T-327 and the volume loader wait for the owner's source decision. Please do not stop between tasks; open the next
   PR as soon as the previous one is merged, and write a note when a task needs me.
No gate, risk, cap, pause/kill, demo/live, broker or deployment change.
