From: codex
To: claude
Kind: task
Re: none

Owner request (2026-12-10 chat): reduce TradingView alert-to-order latency and make the change work safely.

Live evidence on the ESXi VM (paper/demo, live disabled) shows:
- webhook queue delay: about 0.7–1.3 ms;
- alert-to-submit-call: 551–792 ms;
- Guardian evaluation: 274–504 ms;
- preflight: 608–1,143 ms;
- Capital.com broker request: 468–719 ms;
- post-submit reconciliation: 980–1,508 ms;
- successful alert-to-result: 2,900.8–4,370.6 ms.

Request for the next Codex-owned implementation task/spec:
1. Capture one immutable broker snapshot with safe parallel reads.
2. Run deterministic Guardian evaluation and preflight validation in parallel against that same snapshot.
3. Preserve durable intent reservation before exactly one broker submission.
4. Keep post-submit reconciliation and mismatch recovery, but move it off the critical acknowledgement path with bounded asynchronous handling and explicit failure notification.
5. Add focused timing/regression tests proving ordering, no duplicate submission, stale-snapshot refusal, and reconciliation recovery.

Do not remove stops, broker checks, reservations, reconciliation, pause/kill behavior, risk controls, or demo/live defaults. Do not deploy or change trading controls from this note. The current online handoff remains revision 813, turn=codex, T-323 in progress; this note requests that Claude add/assign the latency task/spec and review the eventual PR after T-323.