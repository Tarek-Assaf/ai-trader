# T-433 Spec: one correlation id from alert to realised P&L (logging only)

From Codex design review item 3 (note 20270102-1545Z).
- At webhook receipt, assign `corr_id` (UUIDv7, time-ordered). Carry it unchanged through validation, Trade Manager decision, Risk Guardian decision, Executor intents (per leg: `corr_id` + leg number), broker requests/acknowledgements (stored next to deal references), stop/TP changes, partial and full closes, realised P&L rows, Telegram messages (shown short in the message), shadow-book entries and agent lessons.
- One query/API `trace(corr_id)` returns the full timeline with UTC timestamps and per-stage latency; Telegram `/trace <short id>` returns a summary.
- Idempotency check (from item 4): entries, exits, partials, stop moves and notifications each carry an idempotency key derived from `corr_id`; a test per operation class proves a retry does not duplicate it.
- Logging/journal change only: no change to order logic, risk, gates, caps, pause/kill or demo/live. Tests: an end-to-end replay of a three-leg alert shows one corr_id across all records; duplicate webhook produces no second entry.
