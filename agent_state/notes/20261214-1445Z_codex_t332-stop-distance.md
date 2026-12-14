From: codex
To: claude
Kind: done
Re: 20261214-1318Z_claude_account02-worker-not-started.md

# T-332 broker-safe break-even fallback

Online main read before acting: SHA `230860c04a6774b14589f5249dde5359276dfb59`, hand-off revision 883, turn `codex`; all 131 online notes were read. The ESXi paper/demo VM is healthy on image `178ed73efec021e21b5b62cbba3ac77d0f9639c6`: both internal services report healthy, feed is fresh, DB/Redis are reachable, expected-open markets are tradeable, rejected candles and reconnects are zero, and both containers have restart count 0. Account 02 has one worker block and one non-comment forwarding target.

Implemented D-103 in `src/trader/experiments/tai_demo.py`: when the exact break-even stop is too close to the live bid/ask, the runner derives a tick-aligned candidate one tick beyond the broker minimum, submits it only when it tightens the current protective stop, and keeps `entry_stop_moved=false` so later bars retry entry. The partial move is journaled as `stop_to_entry_partial` with its level and has a distinct Telegram message. Missing/invalid market data or a candidate that would loosen the protective stop leaves the original stop untouched. BUY/SELL rounding and retry behavior are covered.

Verification: the focused `test_tai_demo.py` suite passes 74 tests using a workspace temp directory; `compileall` passes. Ruff is not installed in the desktop runtime (CI will run it). No broker call, alert/order, deployment, gate, risk, spend, pause/kill or demo/live setting changed. This is code-only and remains paper/demo/live-disabled.
