# T-379 bounded failure-drill evidence

## Scope and safety

This is an offline/read-only drill of existing fail-closed paths. No network,
Capital.com, Redis, control, alert, order, credential, gate, risk, spend, pause,
kill, or demo/live setting was changed. No fault was injected into the active
ESXi guest.

## UTC evidence window

- ESXi read-only validation: `2026-12-25T01:28:52Z` to `2026-12-25T01:28:55Z`.
- Focused offline tests: `2026-12-25T01:30Z` (desktop UTC run; no external calls).

## Drill matrix

| Failure | Existing path exercised | Expected safety result | Evidence |
| --- | --- | --- | --- |
| Redis/leader loss before an entry | `RuntimeService` and `OrderManager` Redis-loss tests | Runtime degrades or submission fails closed; no broker call/new entry; alert is emitted | `tests/unit/test_runtime.py::test_redis_failure_degrades_and_never_runs_the_loop`; `tests/unit/test_order_manager.py::test_redis_loss_before_order_fails_closed` |
| Capital.com/network transport loss | transient and lasting `NetworkDown` fixtures | Brief outage retries without a pause; lasting outage latches `broker_unreachable`, blocks entries, then clears only after broker recovery; stronger pauses are preserved | `tests/unit/test_order_manager.py::test_a_brief_network_error_is_retried_without_pausing`; `test_a_lasting_network_error_pauses_itself_and_clears_when_the_broker_answers`; `test_a_network_error_never_overwrites_a_stronger_pause`; `test_an_entry_during_a_network_outage_is_skipped_without_a_latched_preflight_pause` |
| Capital.com HTTP 5xx during stream backfill | stream backfill server-error fixture | Reconnect/backoff path runs; no exception loop or unsafe entry | `tests/unit/test_capital_com_stream.py::test_server_error_during_backfill_still_reconnects` |
| Broker refusal | refusal fixture (`status_code=400`) | Reconciliation failure latches `broker_reconciliation_failed`; no order is accepted | `tests/unit/test_order_manager.py::test_a_refusal_from_the_broker_still_latches_the_pause` |

## Results

With `PYTHONPATH=src` and a workspace-local temporary directory, the focused
commands passed:

```text
python -m pytest -q tests/unit/test_runtime.py tests/unit/test_order_manager.py \
  -k "redis_loss_before_order_fails_closed or transient_broker_errors_are_classified or brief_network_error or lasting_network_error or refusal_from_the_broker or network_error_never_overwrites or entry_during_a_network_outage or cycle_failure_alerts_once"
8 passed, 77 deselected

python -m pytest -q tests/unit/test_capital_com_stream.py tests/unit/test_api_startup.py \
  -k "server_error_during_backfill or reconnects_resubscribes_and_backfills or connect_failure_reports_reconnect_and_recovers or redis"
3 passed, 31 deselected
```

## Active ESXi status (read-only)

Target `192.168.255.1` responded as `tassaf`; DNS resolved `github.com`; the
`ai-trader` and `ai-ngrok` containers were running with restart count `0`.
`/health` was healthy, paper/demo with live trading disabled, DB/Redis
reachable, `feed_stalled=false`, `reconnect_count=0`, and root disk usage was
31%. The market was closed, so no missing bars were treated as a fault.

No runtime failure was present to recover. The drills therefore validate the
existing deterministic fail-closed behavior rather than claim a live outage.
