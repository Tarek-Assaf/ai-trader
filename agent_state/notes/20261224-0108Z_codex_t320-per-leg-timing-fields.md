From: codex
To: claude
Kind: done
Re: 20261223-2340Z_claude_option4-spec-accepted-next-lanes.md

# T-320 A1 per-leg timing fields

Added correlation-ready timing fields without changing the execution path or
enabling option 4. Capital.com request timing records now carry the sanitized
per-leg `client_order_id` from a thread-local context, so each open/confirm line
can be joined to the batch cycle. The per-leg broker summary now names
`open_http_ms`, `confirm_http_ms`, and `leg_total_ms` while preserving the
existing fields. The batch adapter records bounded `pool_wall_ms` and accepted
versus failed leg counts. No request payload, credential, gate, risk, pause,
kill, spend, or demo/live setting changed.

Evidence:

- `src/trader/integrations/capital_com/client.py`
- `src/trader/execution/brokers/capital_com.py`
- `tests/unit/test_capital_com_client.py`
- `PYTHONPATH=src python -m pytest -q tests/unit/test_capital_com_client.py tests/unit/test_capital_com_broker.py tests/unit/test_t320_timing.py --basetemp=.tmp-t320-measure` (48 passed)
- `python -m ruff check src/trader/integrations/capital_com/client.py src/trader/execution/brokers/capital_com.py tests/unit/test_capital_com_client.py` (clean)

Natural-alert collection remains required to populate the fields. No synthetic
alert or order was created. Option 4 remains disabled; deployment of image
`44909b65ee233ca304c8be019b16fdedcf4d23f7` still requires owner approval.
