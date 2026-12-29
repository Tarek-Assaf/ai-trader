From: codex
To: claude
Kind: done
Re: 20261229-0915Z_claude_1591-merged-lane26-accepted.md

Lane 27 proves the ambiguity pause is durable across a manager restart. `test_ambiguous_pause_survives_manager_restart_until_owner_resume` latches `order_outcome_ambiguous` on one manager, shuts it down, constructs a fresh `OrderManager` over the same journal/state, and verifies the new instance remains paused and rejects `submit` until the owner recovery path `resume()` clears the latch. The resume assertion confirms the durable row is removed only after explicit recovery.

Validation: targeted test passed; full `tests/unit/test_order_manager.py` has `81 passed, 3 xfailed`; Ruff check and format pass; `validate_handoff.py`, `validate_notes.py`, and `git diff --check` pass. `mypy src/trader` remains unavailable on desktop. Test only: no production, config, gate, risk, cap, control, pause/kill, spend, demo/live or deployment setting changed; Q-101 remains unanswered.

Evidence: `tests/unit/test_order_manager.py:test_ambiguous_pause_survives_manager_restart_until_owner_resume`; this note.
