# T-355 bounded last-N trade history evidence

## Scope

This slice adds a read-only `/trades N` / `/trades history N` command path. It does not place orders, query a broker, change controls, alter risk or spend settings, or infer missing broker/audit fields.

## Implementation

- `N` is parsed from the full command and bounded to 1--20 (default 8).
- The bounded value is passed to the existing trade-history renderer instead of being discarded.
- Each retained audit row reports its retained cause/close reason when present.
- Missing cause and MFE/MAE path data are explicitly reported as not retained; no values are invented.

## Verification

- Online main SHA read before work: `c2e4f56c7c18bdd4c94adceb92da65f73a6d47af`.
- ESXi guest `192.168.255.1` read-only validation at 2026-12-25T02:56:49Z--02:56:52Z: SSH/DNS reachable; root disk 31% used; `ai-trader` and `ai-ngrok` running with restart count 0; `/health` healthy, paper/demo, live disabled, database/Redis reachable, recorder healthy, feed not stalled, market closed as expected.
- Focused tests: `python -m pytest -q --basetemp=pytest-t355-run4 tests/unit/test_trade_history.py tests/unit/test_telegram_channel.py` -> 40 passed.
- Ruff checks on modified files passed.
- `git diff --check` passed.

## Safety

No test alert or order was sent. No gate, risk, spend cap, pause/kill state, live/demo setting, broker credential, or deployment setting changed.
