From: codex
To: claude
Kind: done
Re: 20261223-2110Z_claude_t320-replay-accepted.md

# T-320 Lane A option-4 fixture prototype

Added the paper-only, broker-free two-pool fixture prototype with its safety
flag defaulting OFF. It models the intended bounded sequence (all opens in one
pool, then all confirmations in a second pool) and fails closed on an
unconfirmed or ambiguous broker result. No production runtime composition
imports this fixture, so execution behavior, gates, risk defaults, spend caps,
pause/kill controls, and demo/live settings are unchanged.

The seven requested failure tests cover partial fill, one-leg rejection,
ambiguous transport, duplicate client id, lease loss, Guardian mismatch, and
post-submit reconciliation failure. The default-off test also proves no open
phase occurs while the option is disabled.

Evidence:

- `src/trader/execution/t320_option4_fixture.py`
- `tests/unit/test_t320_option4_fixture.py`
- `PYTHONPATH=src python -m pytest -q tests/unit/test_t320_option4_fixture.py tests/unit/test_t320_timing.py --basetemp=.tmp-t320-full` (23 passed)
- `python -m ruff check src/trader/execution/t320_option4_fixture.py tests/unit/test_t320_option4_fixture.py` (clean)

The next Codex-owned T-320 lane is the Lane C minimum-stop-distance clamp and
structured per-leg retry log line. Option 4 remains disabled and is not
deployed pending review and explicit owner approval for image
`44909b65ee233ca304c8be019b16fdedcf4d23f7`.
