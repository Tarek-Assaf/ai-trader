# Spec: Agent organization (Chief, workers, Auditor)

Owner direction, 29 Dec 2026 (chat): "Agents do jobs. Chief takes a look at everything. Agents don't know the source of the strategy. Agents can't communicate so they can't work together and give us false ideas. Someone like a strategy guardian or auditor that can validate if it's working fine, if it's the best, any mistakes and more stuff."

Status: DRAFT, owner reviewing the high-level design before coding (29 Dec 20:03). Build in stages. Starts after the open tasks in note 20261229-1010Z close. Nothing here changes `config/risk.yaml`, gates, AI caps, pause/kill or demo/live.

## 1. Principles
1. **One job per agent.** Each agent has one role, its own prompt in `src/trader/agents/prompts/`, its own tool allow-list and its own budget.
2. **Hub and spoke.** Worker agents never talk to each other. Every task comes from the Chief and every result goes back to the Chief. Enforced in code: an agent's tool set has no "message another agent" tool; the message bus rejects worker-to-worker messages (test).
3. **Blind evaluation.** The Auditor and the Tuner see strategies under an opaque id (`strat-<hash>`). They do not see who proposed it, which agent built it, its name, or earlier verdicts. The mapping lives only in the Chief's store. Enforced by a redaction layer before any prompt (test).
4. **Independent verdicts.** The agent that creates a strategy never tests or grades it. Tests are run by code (Strategy Lab, shadow book); verdicts come from the code gates, then the owner.
5. **Engines stay code.** Data, Risk Guardian, Order Manager, journal, reconciler and P&L are plain code. Agents read them through read-only tools. Safety invariants in ARCHITECTURE.md section 12 stay in force.
6. **Everything logged.** Every task, message, tool call, verdict and fix request is written to the audit log under a `task_id`, so any decision can be traced.

## 2. Roles
| Agent | Job | Can | Cannot |
|---|---|---|---|
| **Chief** | Oversees everything; assigns tasks; routes fix requests; daily summary to the owner | Read all reports and system health; create/assign tasks; message the owner | Place/close orders; change risk, gates, caps; clear pause/kill; deploy; see raw secrets |
| **Auditor** (strategy guardian) | Blind review of every strategy and every agent output: look-ahead bias, overfitting, data leakage, missing costs, too few trades, multiple-testing, regime dependence, claims without evidence, is it better than the current best and than random | Read evidence by opaque id; issue verdicts `pass_to_gate` / `fix_requested` / `reject` with reasons; alert the owner directly on safety issues | Approve a strategy or trade on its own; edit code or data; talk to workers |
| **Executor** | The ONLY component that sends, modifies or closes orders at the broker | Receive approved instructions (from the Trade Manager after the Risk Guardian, or from the deterministic kill/pause path) and send them; confirm fills; journal | Decide anything; it is deterministic code (Order Manager + Capital.com adapter), holds the broker keys, no LLM |
| **Research** | Find patterns and turn them into candidate strategies from the lake | Read the lake; request Strategy Lab runs; write proposals | Grade its own work; see holdout data |
| **Tuner** | Improve a candidate within limits (stops, filters, sessions, timeframes, exits) | Request backtests on the training range only; read why runs failed | See the holdout; exceed the trial budget; see the strategy source |
| **Performance** | Explain each closed trade (win and loss), detect strategy decay, write lessons | Read journal, bars, alerts; write lessons and decay alerts | Change parameters |
| **Collector** | Pulls everything we use: live and historical prices, volume, news and headlines, economic calendar, macro series, TradingView alerts; keeps the lake current | Run the code collectors on schedule through the API Gate and Web Gate; propose new sources to the Chief | Bypass the gates; edit stored data in place |
| **Data steward** | Watch feeds and the lake: gaps, stale or wrong data | Read feeds, lake health; raise data alerts | Edit data in place |
| **Ops** | Watch containers, disk, backups, latency | Read health, logs, metrics; open tickets | Restart, deploy, change config |
| **Trade Manager** | Approve/skip signals and manage open trades; takes owner orders in chat | Decide entry, skip, tighten stop, partial close, close, within the permissions the owner has switched on | Remove or widen a stop; exceed size or loss limits; bypass the code floor |
| **API Gate** | Single doorway for every external API (broker reads, data providers, LLM providers, Telegram) | Hold keys (code), enforce rate limits and quotas, provider health, failover, cost ledger; an AI layer flags odd responses | Let any agent call an API directly; expose secrets to agents |
| **Web Gate** | Checks everything found online before any agent uses it | Fetch, sanitize, label as data, score source reliability, cross-check claims across independent sources, reject unsourced or injected content | Pass on instructions found in web text; let unverified claims reach the Chief as fact |

## 2b. Speed (hot path)
- Hot path: signal -> Trade Manager decision -> Risk Guardian -> Executor -> broker. Nothing else sits on it. Chief, Auditor, Research, Tuner, Performance, Collector and the gates' AI layers work asynchronously and never block a trade.
- Targets: alert-to-entry median <= 1.5 s, p95 <= 2.5 s (T-320); Trade Manager decision budget 400 ms; Risk Guardian < 50 ms.
- The Trade Manager decides mostly ahead of time: it keeps standing instructions per instrument and session (allowed/blocked, size factor, stop policy), refreshed in the background, so at alert time it applies them in code. An LLM call at alert time is used only when the standing instruction says "ask", with a fast model and the 400 ms budget; on timeout the standing instruction or current code rules apply.
- Trade management (stop moves, partial closes) runs on bar ticks from precomputed plans; the AI updates the plan in the background.
- Latency is measured per stage and reported daily; a stage over budget alerts Ops and the Chief.

## 2c. No queues: concurrency and communication
- Every agent runs as its own process (own container or supervised worker) with its own CPU/memory limit, its own LLM budget and its own inbox. One agent's backlog never blocks another.
- Hot path runs inside the trader process on reserved CPU cores (docker `cpuset`), with direct in-process calls only: no message bus, no network hop except the broker. Standing instructions are cached in memory and refreshed from Redis in the background.
- Agent messaging: Redis Streams, one inbox stream per agent (`agent:<name>:inbox`) and one outbox to the Chief. Consumer groups let several copies of the same agent work in parallel. Two priority lanes per inbox (urgent, normal); urgent is read first.
- Non-blocking writes: audit log and journal-adjacent records are written asynchronously (batched), never on the order path; the order journal write stays synchronous (safety).
- API Gate: async HTTP with persistent connection pools (keep-alive, HTTP/2 where the provider supports it), per-provider concurrency limits, immediate failover to the next free provider on 429 or timeout. Broker writes stay in the Executor, not the API Gate.
- Heavy jobs (backtests, tuning, lake downloads) run in a separate worker pool with its own CPU cap, so they can never take CPU from the hot path or the agents. When their backlog grows past a threshold, the autoscaler adds workers (on the VM up to the core budget, then RunPod).
- Timeouts on every call; a stalled agent is restarted by its supervisor; backlog depth per inbox is a metric and alerts Ops and the Chief above a threshold.
- Honest limit: external services (free LLM tiers, data providers, the broker's rate limits) can still make a call wait. The design keeps that wait off the hot path and spreads load across providers; it cannot remove the providers' own limits.

## 2d. Ubuntu VM specification (ESXi guest)
| Item | Minimum | Recommended |
|---|---|---|
| OS | Ubuntu 24.04 LTS, Docker + compose | same |
| vCPU | 8 (2 reserved for the hot path) | 16 (2 hot path, 6 agents and gates, 8 backtest pool) |
| RAM | 16 GB | 32 GB (PostgreSQL 4 GB, Redis 1 GB, trader 2 GB, agents ~0.5 GB each, backtest pool 8-12 GB) |
| Disk | 150 GB SSD | 250 GB SSD/NVMe (lake ~1 GB/year/instrument at 1m plus news, logs rotated, images, backups) |
| Network | stable wired link, low latency to Capital.com (London) | same; NTP time sync on |
| GPU | none (models are hosted) | none |
Codex reports the current guest's vCPU, RAM and disk before stage 1 and says what must change.

## 3. Testing and tuning limits
- Training range 2020-2023, holdout 2024-2025 sealed; only `lab/validator.py` reads the holdout, once per frozen candidate.
- Every variant the Tuner tries is counted; gates apply Holm and Bonferroni over the count (as T-413).
- Walk-forward: positive in at least 4 of 5 folds.
- Must beat a matched random-entry control (as T-381) and survive costs x1.5 and x2.0 (as T-412).
- Trial budget per idea (config, default 40 runs); then stop and report.
- Shadow book on live prices before any demo trade.

## 4. Fix loop
Auditor `fix_requested` -> Chief -> the owning agent -> new evidence -> Auditor again (blind, new opaque id). Maximum 2 fix cycles; on the third problem the Chief brings options and a recommendation to the owner.

## 5. Trade Manager (built with the first stages; permissions switched on by the owner step by step)
- The AI may be more careful than the code, never less. Code floor kept: stop on every trade (tighten only), size and loss limits, kill/pause without the LLM, time budget with fallback to current code rules.
- Permission levels, each switched on only by the owner's explicit order in chat, recorded as a decision: L0 shadow (decides on paper beside live alerts); L1 may skip signals and tighten stops; L2 may take partial profits and close early; L3 may approve entries from findings or owner requests. Demo first, Account 02 before Account 01; live only by separate owner decision.
- Owner orders in chat ("close gold now", "no trades before CPI") go through the Trade Manager, still under the code floor; stop/kill/pause stay deterministic.

## 6. Build stages
1. Message bus with hub-and-spoke enforcement, audit log, opaque-id redaction layer, API Gate and Web Gate, tests.
2. Chief + Auditor + Trade Manager (at L0 shadow) + Executor wiring (single sender).
3. Performance.
4. Research + Tuner.
5. Collector + Data steward + Ops (collectors already exist as code; the agent schedules and extends them).

## 7. Acceptance tests (each stage)
- Worker-to-worker message rejected; only Chief routes.
- Auditor/Tuner prompts contain no proposer, agent name or prior verdict (redaction test with planted fields).
- No agent module imports broker code; no agent tool writes risk/gate files (existing invariant tests extended).
- Tuner cannot request holdout ranges; trial counter enforced; multiple-testing correction applied at the gate.
- Fix loop stops at 2 cycles and raises an owner question.
- Kill/pause path works with all agents down.
- Only the Executor holds broker credentials and calls broker write endpoints (import and egress test).
- Load test: all agents busy plus a backtest batch running; hot-path latency targets still met, no inbox blocks another.
- Hot-path latency test: Trade Manager standing-instruction path adds <= 50 ms; LLM path respects the 400 ms budget and falls back.
- Free-first model chain with Claude last; caps unchanged.
- No agent opens a network connection except through the API Gate or Web Gate (import/egress test).
- Web Gate strips planted instructions and marks unverified claims (fixture with an injected page).
- Trade Manager: cannot widen or remove a stop, exceed size or loss limits, or act above its switched-on level (tests per level); timeout falls back to code rules.
