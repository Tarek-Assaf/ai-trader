# T-356 knowledge-answer coverage evidence

## Scope and safety

This change is read-only answer coverage. It adds an allow-list for the existing
T-331 loss-autopsy, T-342 trade-path, and T-350 weekly-lesson evidence files.
It does not access a broker, send an alert or order, or change a gate, risk,
spend cap, pause/kill state, credential, or demo/live setting.

## UTC evidence window

- Online `main` read: `2026-12-25T02:26:06Z` to `2026-12-25T02:28:55Z`.
- Implementation and focused tests: `2026-12-25T02:32:16Z`.
- Active ESXi guest read-only validation: `192.168.255.1`, `2026-12-25T02:28:55Z`.

## Change

`KnowledgeHandler` now reads only these additional, repository-owned files:

- `docs/evidence/t331_loss_autopsy.md`
- `docs/evidence/t342_trade_paths.json`
- `docs/evidence/t350/t350_weekly_lessons.json`

Each answer cites the file and its embedded or file-update date. If a requested
field is absent, the answer preserves the source's missing-field/no-causality
limitation rather than inventing a number or causal explanation. Custom state
directories do not implicitly read the repository evidence directory; callers
must opt in with `evidence_dir`.

## Verification

- `python -m pytest -q --basetemp=pytest-t356-run4 tests/unit/test_chat_knowledge.py`
  -> **17 passed**.
- `python -m ruff check src/trader/channels/knowledge.py tests/unit/test_chat_knowledge.py`
  -> passed.
- `git diff --check` -> passed.

The ESXi guest remained healthy: `ai-trader` and `ai-ngrok` were running with
restart count 0, `/health` was healthy in paper/demo with live disabled, DB and
Redis were reachable, the feed was not stalled, and the market was closed.
