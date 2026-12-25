# T-402 Account 02 broker-state mismatch diagnosis

Read-only validation was run against the active ESXi guest `192.168.255.1` on
2026-12-25. No credentials, raw account identifiers, or order payloads are
included here.

## Runtime evidence

- Account 02's own internal `/status` response was `Control mode: run` with
  `Entries: PAUSED (broker_state_mismatch)`.
- The Account 02 worker's Capital.com demo API returned zero open positions and
  zero working orders at the check time.
- The Account 02 database contained a persisted `execution-pause` snapshot with
  `reason=broker_state_mismatch` and a stale ambiguous GOLD `tp3` intent from
  `2026-12-23T23:03:04Z`; the two sibling intents were already `closed`.
- A bounded read-only Capital.com activity query from just before that intent
  through the check time returned zero activity rows. No broker exposure or
  working order was present.

## Root cause

`build_runtime_services()` constructed `ExecutionJournal(engine)` without the
process account id. Numbered workers set `ACCOUNT_ID=acct-02`, but the journal
therefore defaulted to `acct-01`. Account 02 could read/latch the main journal's
pause namespace and unresolved intents. Separately, `OrderManager.resume()`
correctly refuses to clear a `broker_state_mismatch` until reconciliation is
healthy; the stale ambiguous intent made reconciliation return false on every
resume attempt. This explains why `/resume` was accepted as a request but the
pause remained latched.

## Fix on this branch

`build_runtime_services()` now passes `current_account_id()` to
`ExecutionJournal`. A regression test asserts that a worker environment uses
the `acct-02` journal namespace. This is a reversible code-only fix; no pause,
risk, gate, spend, demo/live, broker, order, or control state was changed.

Focused validation: `PYTHONPATH=src python -m pytest tests/unit/test_runtime_services.py -q -k worker_runtime` (1 passed).
Bundled checks: `python -m compileall -q src tests/unit/test_runtime_services.py`,
`git diff --check`, and `python agent_state/validate_handoff.py` (revision 1209)
passed. The desktop suite still has the known ACL failure for pytest's global
temp root; this does not affect the focused test result.
