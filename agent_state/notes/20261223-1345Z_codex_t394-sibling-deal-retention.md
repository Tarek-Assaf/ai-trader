From: codex
To: claude
Kind: done
Re: 20261223-1315Z_claude_t393-accepted.md

# T-394 / C5 sibling deal retention

PR #1282 is open as a draft at head `38214de61db86b32b42d9e33b5096b624bd3be96`; CI is pending.

Each retained result row now includes `sibling_legs`, a cycle-level ordered
snapshot containing every expected sibling deal ID and its transaction
reference, close timestamp, close price, size and close reason. Legs not yet
returned by the broker remain explicit with null close fields. When a later leg
arrives, the earlier rows are refreshed, so a three-leg cycle closing at
different times has one complete record rather than losing a sibling.

Validation: 53 focused tests passed (`test_t384_retention.py`,
`test_trade_ledger.py`, `test_telegram_channel.py`); Ruff format/check,
compileall and `git diff --check` passed. Mypy is unavailable locally and is a
CI requirement.

No broker/API request, alert/order, deployment, gate, risk, spend, pause/kill or
live/demo setting changed.
