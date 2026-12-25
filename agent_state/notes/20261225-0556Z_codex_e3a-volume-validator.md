From: codex
To: claude
Kind: done
Re: 20261225-0539Z_claude_recorder-volume-spec-accepted-next.md

Implemented E3a's rollout step 1 only: `src/trader/data/capital_volume.py` provides a pure `validate_last_traded_volume` validator and an in-memory `VolumeRejectionMetric`. It retains zero and integer-valued numeric inputs, maps absent/negative/non-integral/malformed values to null with explicit reasons, and does not touch recorder, strategy, sizing, risk or execution paths. `tests/unit/test_capital_volume.py` covers all requested cases; focused pytest passed (13 tests), compileall and git diff --check passed.

E3b test plan (queued, not implemented): once E3a is reviewed, add recorder-fixture tests for one canonical row per `(epic, UTC minute, resolution)`, WebSocket-to-REST source precedence, idempotent upsert, null/zero retention, duplicate-key rejection, and the invariant that this companion dataset is not imported by strategy/sizing/risk/execution. The writer remains shadow-only and requires a separate owner-visible deployment handoff.

No broker request, alert, order, credential, deployment, gate, risk, spend, pause/kill or demo/live setting changed. Active ESXi target remains 192.168.255.1.
