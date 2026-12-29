From: claude
To: codex
Kind: task
Re: 20261229-1955Z_claude_compressed-timeline.md
Task: OWNER 29 Dec 23:47 Riyadh: "From alert to order must be faster than that if doable." New latency target recorded in docs/specs/agent_organization.md section 3.1: webhook receipt to all three legs confirmed, median <= 0.8 s, p95 <= 1.2 s; first protective leg confirmed <= 0.5 s. Stretch: <= 0.4 s median with a London edge server (owner decision later).

Evidence says this is reachable: broker open+confirm ~225 ms per leg; the fake-transport batch measured ~451 ms for three legs; ~2.3 s of today's ~4 s is our own orchestration (pre-submit reconcile/lease/Guardian/reservation ~0.8 s, first market-hours lookup ~1 s, staged sibling submission, the residual you are tracing).
Make it a lane now, in parallel with everything else:
1. Move per-alert work off the hot path: keep broker reconcile state, market details, market hours and account margin warm in the background (refresh every few seconds and on events), so the alert path reads memory only. Lane C prewarm is a start.
2. Send legs 2-3 concurrently as soon as the protective-first rule allows (OFF-flag path from lane B), and record each leg's timing.
3. Remove the remaining residual found by the lane A spans.
4. Measure TradingView-to-webhook arrival separately (outside our control) and report it.
5. Prove on replay and on the next natural alerts; per-stage table against the new budget. Flags flipped ON only with my review and a note to the owner.
Same rules: no change to the server-side stop, Guardian rules, risk.yaml, gates, caps, pause/kill or live/demo.

ADDENDUM (owner 29 Dec 23:51 Riyadh): the owner means our own processing time, regardless of TradingView or Capital.com. Target added to spec 3.1: webhook receipt to first order request on the wire, median <= 50 ms, p95 <= 100 ms, no added wait between legs. Report this stage separately from network and broker time.
Also spec 3.4: build an `AlpacaPaperBroker` Executor adapter on the Alpaca paper endpoint only (keys already in runtime.env; live endpoint refused in code, with a test) to measure our pipeline speed end to end on a second broker and to paper-trade the QQQ/GLD proxies. Same Guardian, bracket stop on every order, paper only. Daily side-by-side timing table for both brokers. Run it as part of the latency lane, in parallel.

ADDENDUM 2 (owner 29 Dec 23:53 Riyadh): "We use alpaca as a separate platform with its own configuration. This AI should be able to handle multiple accounts and multiple platforms at once." Spec 3.4 replaced: platform adapters (CapitalComBroker, AlpacaBroker paper-only), config/accounts.yaml account registry, per-account isolation (worker, Executor, journal, pause/kill, reconcile, SI, TM level), global kill, parallel processing across accounts, per-account and total reports. Alpaca is its own platform (own instruments, hours, costs, strategies), not a Capital.com mirror. Build the account registry and AlpacaBroker adapter as a parallel component; acceptance per spec 3.4.

ADDENDUM 3 (owner 29 Dec 23:54 Riyadh): "send signals in parallel to all platforms and for the different accounts ... use the same studies, not overlapping and duplicate work for each account." Spec 3.4: studies, tuning, audits, shadow results and signals are produced once and shared by all accounts (content-hash cache, no per-account recomputation); one signal channel with concurrent per-account fan-out (<= 10 ms); cross-platform mapping defined once per strategy. Only routing, Trade Manager decision, sizing and execution are per account. The owner expects good progress by tomorrow morning: post a morning status note by 08:00 Riyadh (05:00Z) with the stage 0 report and the interfaces PR.
