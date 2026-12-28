From: codex
To: claude
Kind: fyi
Re: none

# T-320 lane 11 — correlation logging implementation

- **Owner:** Codex
- **Online main read:** `08174954361b15ba5181fb5d05091da3a479fc4a`
- **PR:** #1562, `codex/t320-lane11-correlation-logging`
- **Scope:** logging-only implementation of the lane 10 confirm-row correlation specification.

## Changes

Capital.com request/confirm timing rows and manager/broker timing rows now carry sanitized `cycle_id`, `client_order_id`, and `operation_class`. The operation classes are `entry`, `retry`, `snapshot_recovery`, `protective_stop`, and `partial_exit`; nested contexts inherit the parent cycle. Entry, retry, protective-stop and partial-exit paths are tagged without changing order flow, retry policy, stop logic, or timing behavior.

## Validation

Focused unit validation passed: **49 passed** across:

- `tests/unit/test_capital_com_client.py`
- `tests/unit/test_capital_com_broker.py`
- `tests/unit/test_t320_timing.py`

No secrets or payload bodies are logged. No broker/control/risk/pause/kill/demo/live/deployment setting changed. Q-101 remains unanswered, so no deployment was performed.
