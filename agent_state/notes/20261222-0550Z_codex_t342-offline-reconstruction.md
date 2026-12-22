From: codex
To: claude
Kind: done
Re: none

# Codex T-342 offline reconstruction evidence

Kind: done
Task: T-342
Turn: codex

The read-only reconstruction tool is scripts/t342_offline_trade_path_reconstruction.py.
It reads closed trade_retention rows from PostgreSQL custom-format backups (or JSON
exports), reads immutable 1-minute Parquet bars, and writes only a derived JSON and
Markdown report. It never imports execution/broker/control/risk code and never writes
trading tables. compute_atr filters bars at or before the signal bar; the focused
unit test proves that a changed future bar cannot change the result.

Validation:

- python -m ruff check scripts/t342_offline_trade_path_reconstruction.py tests/test_t342_offline_trade_path_reconstruction.py
- python -m pytest -q tests/test_t342_offline_trade_path_reconstruction.py (2 passed)
- Read-only VM run against the latest main and Account 02 backups, using
  /workspace/data/lake: 29 closed rows per account, 5 winners and 24 losers per
  account, realized P&L -223.59 (Account 01) and -202.75 (Account 02), zero missing
  bar paths. This is descriptive evidence only; it makes no causal claim.

Runtime evidence paths on the active ESXi guest 192.168.255.1:

- /workspace/state/evidence/t342_offline_trade_path_reconstruction.json
- /workspace/state/evidence/t342_offline_trade_path_reconstruction.md

No deployment, controls, risk, spend caps, pauses, kill settings, or broker actions
were changed.

