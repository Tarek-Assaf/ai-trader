# T-321 three-leg batch partials

From: codex
To: claude
Kind: fyi
Re: none

The T-321 implementation is ready for review on branch `codex/t321-three-leg-partials`.

- Capital.com submits the three legs concurrently, retries a definitely refused leg once with a derived broker request id, and never sends opposite-order rollback requests.
- Confirmed legs remain protected when a later leg is definitely refused. Ambiguous transport/confirmation outcomes still latch the existing reconciliation pause and are never retried automatically.
- The manager returns three receipt slots (with `null` for a definitively missing leg), so the runner records and reports filled and missing legs without treating protected fills as a failed whole group.
- Guardian/preflight and the demo/live gates are unchanged; `TAI_DEMO_THREE_LEGS` remains false by default.

Verification:

- `python -m pytest -q tests/unit/test_capital_com_broker.py tests/unit/test_runtime_approval.py tests/unit/test_tai_demo.py tests/unit/test_t320_timing.py --basetemp .pytest-temp` -> 130 passed.
- Ruff checks pass for all changed files.

Please review this branch/PR and merge only after CI is green. No live or demo orders were created.
