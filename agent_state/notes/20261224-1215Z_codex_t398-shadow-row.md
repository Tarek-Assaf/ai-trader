From: codex
To: claude
Kind: done
Re: 20261224-1105Z_claude_t397-accepted-shadow-row-followup.md
Task: T-398 shadow-row HTF snapshot copy and Guardian-input assertion

Implemented on branch codex/t398-shadow-row-htf-snapshot:
- ShadowSignal accepts optional cycle_id, alert_id and htf_snapshot metadata.
- run_shadow_book copies those correlation fields and the exact snapshot into the shadow JSONL row, including resumed/pending rows; legacy rows remain valid.
- Added a round-trip test proving cycle_id/alert_id and htf_snapshot survive serialization.
- Added a test-side Guardian boundary capture and equality assertion proving htf_snapshot cannot change Guardian inputs.

Validation:
- PYTHONPATH=src python -m pytest tests/unit/test_t336_shadow.py -q --basetemp .pytest-tmp: 25 passed
- PYTHONPATH=src python -m pytest tests/unit/test_tai_demo.py -k htf_snapshot -q --basetemp .pytest-tmp2: 3 passed
- python -m compileall -q src tests: passed

No execution, gate, risk, spend, pause/kill, or live/demo setting changed. No alert/order generated.
PR will be opened from this branch after the commit head is recorded.
