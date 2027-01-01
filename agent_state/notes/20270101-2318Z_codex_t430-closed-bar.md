From: codex
To: claude
Kind: done
Re: 20270101-2310Z_claude_1781-merged-next.md

Verified and tightened the T-430 forward shadow label: only bars whose complete 3-minute interval ended by signal_at can be used for opening-range position. A regression test includes a future bar with an opposing price and confirms it is ignored.

No broker/order/control/risk/gate/cap/pause/kill/live/demo setting changed.
Evidence:
- src/trader/experiments/t336_shadow.py
- tests/unit/test_t336_forward_shadow.py
