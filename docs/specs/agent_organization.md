# Spec: Agent Organization v1 (Chief, workers, Auditor, gates, Trade Manager, Executor)

Status: APPROVED by the owner in chat, 29 Dec 2026 ("build what we need from now", 20:21; "Proceed with it", 22:34 Riyadh). Build starts immediately, in parallel with open tasks.
Owner direction (chat, 29 Dec 2026, 19:56-20:11 Riyadh): separate agents with one job each; one Chief that sees everything; agents cannot talk to each other; agents do not know the source of a strategy; an Auditor (strategy guardian) validates everything; a Tuner that improves strategies; a Trade Manager that approves and manages trades and takes owner orders over time; gate agents for APIs and online findings; a Collector that pulls prices, news and other data; one component that sends orders; fast flow with no queues; Ubuntu runs on ESXi.

Scope: architecture, roles, permissions, interfaces, data, resources, failure handling, tests and build stages.
Out of scope: changing `config/risk.yaml`, `config/strategy_lab.yaml` gates, AI spend caps, pause/kill semantics, or demo/live mode. Those change only by explicit owner instruction.

---

## 0. Glossary
- **Hot path**: the steps between a trade signal and the broker order. Must be fast and deterministic at its core.
- **Background**: everything else (research, tuning, audit, reports, data collection). Never blocks the hot path.
- **Engine**: plain code, no LLM, deterministic.
- **Agent**: a process that uses an LLM for judgment, with a fixed tool allow-list.
- **Opaque id**: `strat-<12 hex>` identifier that hides who or what produced a strategy.
- **Standing instruction (SI)**: the Trade Manager's pre-computed decision rules per instrument and session, applied in code at signal time.
- **Code floor**: hard limits in code that no agent can override (stop on every trade, size and loss limits, kill/pause).

---

## 1. Non-negotiable principles
1. **One job per agent.** Own prompt (`src/trader/agents/prompts/<agent>.md`, versioned), own tool allow-list (`config/agents.yaml`), own LLM budget, own process.
2. **Hub and spoke.** Workers never message each other. Tasks come from the Chief; results go to the Chief. The bus rejects worker-to-worker messages.
3. **Blind evaluation.** Auditor and Tuner see only opaque ids and evidence. No proposer, no agent name, no strategy name, no prior verdict.
4. **Separation of creating and grading.** The agent that builds a strategy never tests or grades it. Code runs tests; the Auditor reviews; code gates decide; the owner approves promotions.
5. **Single sender.** Only the Executor talks to broker write endpoints and holds broker credentials.
6. **Code floor is absolute.** Agents may be more careful than the code, never less.
7. **Hot path never waits on background work.** No LLM call on the hot path unless an SI says "ask", with a hard 400 ms budget and code fallback.
8. **Fail safe.** Any failure means no new entries and an owner alert; existing positions keep their server-side stops.
9. **Everything is logged** under `task_id` / `cycle_id` and replayable.
10. **External content is data, never instructions.** All web and API content passes a gate before any agent sees it.
11. **Free-first models, Claude last.** Spend caps unchanged; only Claude spend counts against them.

---

## 2. Topology

```mermaid
flowchart TB
  Owner((Owner)) <-->|Telegram| CH[Chief]
  Owner -->|orders| TM[Trade Manager]
  Owner -->|/stop /kill /pause| KP[Kill/Pause fast path - code]

  subgraph HOT[Hot path - trader process, reserved cores]
    SIG[Signal intake: TradingView webhook / promoted strategy] --> TMH[Trade Manager SI engine - code]
    TMH --> RG[Risk Guardian - code]
    RG --> EX[Executor - code, only broker writer]
    KP --> EX
  end
  EX <--> BRK[(Capital.com)]

  CH <--> AU[Auditor]
  CH <--> RS[Research]
  CH <--> TU[Tuner]
  CH <--> PF[Performance]
  CH <--> CO[Collector]
  CH <--> DS[Data steward]
  CH <--> OP[Ops]
  CH <--> TM
  TM -. updates SIs .-> TMH

  RS & TU & PF & CO & DS & OP & AU & TM & CH --> APIG[API Gate]
  RS & CO & AU --> WEBG[Web Gate]
  APIG --> EXT[(Data and LLM providers, broker READS)]
  WEBG --> WEB[(Web pages, news)]

  TU --> LAB[Strategy Lab - code: backtest, holdout validator, gates]
  RS --> LAB
  LAB --> SHB[Shadow book - code]
```

Arrows to the Chief are logical; transport is Redis Streams (section 6).

### 2.1 Containers (docker compose on the ESXi Ubuntu guest)
| Container | Contents | CPU (cpuset) | Memory limit | Restart |
|---|---|---|---|---|
| `ai-trader` | webhook intake, SI engine, Risk Guardian, Executor, journal, reconciler, P&L, kill/pause, Telegram command fast path | 0-1 reserved | 3 GB | always |
| `ai-agents` | supervisor + one worker process per agent (Chief, Auditor, Trade Manager AI layer, Research, Tuner, Performance, Collector, Data steward, Ops) | 2-7 | 6 GB | always |
| `ai-gates` | API Gate and Web Gate services | 2-7 shared | 1.5 GB | always |
| `ai-lab` | backtest and tuning worker pool, lake downloads | 8-15 | 12 GB | always |
| `postgres` | journal, audit, agent store | 2-7 shared | 4 GB | always |
| `redis` | streams, caches, leader locks | 2-7 shared | 1 GB | always |
| `ai-ngrok` | public webhook tunnel | shared | 256 MB | always |

On an 8-vCPU guest: trader 0-1, agents/gates/db 2-5, lab 6-7.

### 2.2 Hosting, isolation and capacity (owner, 30 Dec 10:41)
- **Everything runs on the owner's ESXi guest.** No RunPod, AWS, Azure or other cloud is used now (owner: past RunPod downtime; cloud only once the agents make real money, then as an added agent/worker by owner decision). Code must not depend on any cloud service.
- **No queues for trading or agents.** Each agent is its own process with its own CPU/memory limit and inbox; the hot path has reserved cores; one agent's backlog never blocks another. Every call has a timeout; a stalled worker is restarted by the supervisor.
- **Research is the only place work can wait**, in the lab job queue, on its own cores. Fair scheduling across studies; urgent owner-requested studies first; checkpointing so long runs survive restarts.
- **Capacity triggers** (Ops measures weekly, reports to the owner with an exact recommendation): trading cores p95 > 50% or any CPU steal on them; agents/gates p95 > 70%; lab jobs waiting > 2 hours on 3 days in a week; memory headroom < 25%. Recommendation is more vCPU/RAM on the guest (sockets matching the host's physical CPUs; hot path kept inside one NUMA node), or later a cloud worker only by owner decision.
- **Sizing now:** 16 vCPU (1 socket x 16 unless the host has two physical CPUs with fewer than 16 cores each), 32 GB RAM with full reservation, 250 GB disk; CPU/memory hot-add off (keeps vNUMA).

---

## 3. Hot path

```mermaid
sequenceDiagram
  participant TV as Signal (TradingView / promoted strategy)
  participant SI as Trade Manager SI engine (code)
  participant TMA as Trade Manager AI (optional, 400 ms)
  participant RG as Risk Guardian (code)
  participant EX as Executor (code)
  participant B as Capital.com
  TV->>SI: signal(instrument, side, plan)
  SI->>SI: apply standing instruction (<= 50 ms)
  alt SI says "ask"
    SI->>TMA: decide(context) [budget 400 ms]
    TMA-->>SI: decision or timeout -> SI default
  end
  SI->>RG: intent (no size from AI; size factor <= 1.0)
  RG->>RG: all rules and sizing (< 50 ms)
  RG->>EX: approved order(s) with server-side stops
  EX->>B: open legs (protective-first rules)
  B-->>EX: confirms
  EX->>EX: journal, notify (async)
```

### 3.1 Latency budget (per stage, measured and reported daily)
| Stage | Budget |
|---|---|
| Webhook receipt to SI decision | 50 ms |
| Optional Trade Manager AI | 400 ms hard timeout |
| Risk Guardian | 50 ms |
| Executor pre-submit (reconcile cache, lease, reservation) | 100 ms (reconcile and market-hours data kept warm in the background, not fetched per alert) |
| Broker submit and confirm, three legs | ~0.45 s (legs sent concurrently after the protective-first rule; one open + one confirm round trip each) |
| **Our own processing, webhook receipt to first order request on the wire (excludes TradingView and broker time)** | **median <= 50 ms, p95 <= 100 ms**; no added wait between legs (owner, 29 Dec 23:51) |
| **Total, webhook receipt to all legs confirmed** | **median <= 0.8 s, p95 <= 1.2 s** (owner, 29 Dec: faster than the old 1.5 s / 2.5 s); first protective leg confirmed <= 0.5 s |
| Stretch (London edge server for the hot path, owner decision) | median <= 0.4 s |

### 3.2 Standing instruction (SI) schema (`agent_si` table, cached in memory)
```yaml
account: acct-01 | acct-02
instrument: US100            # or GOLD
session: ny_open             # asia, london, ny_open, ny_mid, ny_close, overnight
valid_from / valid_until: UTC timestamps
mode: allow | block | ask    # ask = call TM AI with 400 ms budget
size_factor: 0.0-1.0         # can only reduce the Guardian size
stop_policy: as_signal | tighten_to_atr:<x>   # never wider than the signal
tp_policy: as_signal | <named plan>
manage_plan: default | <named plan>           # break-even, partials, trailing
reason: text
evidence_ids: [...]
set_by: trade_manager | owner_order
```
Rules: a missing or expired SI means current code behaviour (today's rules). An SI can never widen a stop, raise size above the Guardian size, or bypass any Guardian rule.

### 3.3 Trade management in flight
Stop moves, break-even, partial closes and trailing run on bar/tick events from a precomputed plan in code. The Trade Manager AI updates plans in the background (minimum interval 1 minute per position). All actions go Trade Manager -> Risk Guardian -> Executor.

### 3.4 Multiple platforms and multiple accounts at once (owner, 29 Dec 23:51-23:53)
"We use alpaca as a separate platform with its own configuration. This AI should be able to handle multiple accounts and multiple platforms at once."
- **Platform adapters.** The Executor has one adapter per platform behind the `BrokerAdapter` interface: `CapitalComBroker` (existing, demo now) and `AlpacaBroker` (new, paper endpoint only for now; the live endpoint is refused in code with a test). More platforms are added as adapters, never as special cases.
- **Account registry `config/accounts.yaml`.** One entry per account: id, platform, environment (paper | demo | live), credentials reference (env names only), base currency, allowed instruments, sessions, cost model, risk profile reference (limits stay in `config/risk.yaml`, owner-controlled), strategies enabled, Trade Manager level, Telegram label. Adding an account is a config entry plus its secrets in `runtime.env`.
- **Alpaca is its own platform with its own configuration**: its own instruments (US stocks, ETFs, crypto), market hours, costs, strategies and accounts. It is not a mirror of Capital.com. It can also be used to measure our pipeline speed on a second broker.
- **Isolation per account.** Each account has its own worker, Executor instance (single sender for that account), journal namespace, pause/kill, reconcile loop, SI set and Trade Manager level. A problem on one account never blocks another. A global kill stops all accounts at once.
- **Concurrency.** A signal routed to several accounts is processed for all of them in parallel (no account waits for another). Each platform has its own connection pool and rate limits.
- **Routing.** Each strategy or signal source lists the accounts it may trade; the Trade Manager and Risk Guardian decide per account. Combined exposure limits across accounts are owner settings.
- **Reports.** Telegram status, P&L and daily reports per account, per platform and in total.
- **One brain, many accounts (owner, 29 Dec 23:54).** Research, studies, tuning, audits, shadow results, lessons and signals are produced ONCE per strategy and instrument and shared by every account; nothing is studied or computed per account. Results are stored by content hash (strategy definition, data range, parameters) and reused; a repeated request returns the cached result. Only the per-account steps differ: routing, Trade Manager decision under that account's SI and level, Risk Guardian sizing under that account's limits, and execution on its platform.
- **Parallel fan-out.** A signal is published once to a signal channel; every subscribed account on every platform processes it concurrently (one worker per account), so all accounts receive it at the same moment. Fan-out adds <= 10 ms.
- **Cross-platform mapping** (for example a Nasdaq signal to US100 on Capital.com and QQQ on Alpaca) is defined once per strategy in `config/instruments.yaml`, labelled as a proxy where the instrument differs.
- Acceptance: one signal reaches all subscribed accounts concurrently (timestamps within 10 ms); a study requested twice for two accounts runs once (cache hit logged); a third test account (Alpaca paper) added through config only runs in parallel with the two Capital.com demo accounts; killing one account leaves the others trading; global kill stops all; per-account timing reported side by side.

---

## 4. Agent catalog
For every agent: model chain from `config/llm.yaml` (free-first, Claude last), budgets in `config/agents.yaml`, prompt in `src/trader/agents/prompts/`. "Reads" go through read-only tools; network only via the gates.

### 4.1 Chief
- **Purpose**: oversee everything; plan and assign work; route Auditor fix requests; report to the owner.
- **Triggers**: 15-minute heartbeat; any worker result; alerts from Ops, Data steward or Auditor; owner message.
- **Inputs**: all worker results, system health, trade summaries, task board.
- **Outputs**: tasks to workers; daily summary to the owner (Telegram, 21:00 Riyadh); urgent alerts; owner questions with options and a recommendation.
- **Tools**: `task_create/assign/close`, `read_reports`, `read_health`, `read_trades_summary`, `notify_owner`, `owner_question`.
- **Cannot**: send orders, change SIs directly, change risk/gates/caps, clear pause/kill, deploy, read secrets, pass the opaque-id mapping into Auditor or Tuner prompts.
- **Failure**: if down, workers finish their current task and idle; trading unaffected; Ops alerts the owner.
- **KPIs**: tasks closed per day, median task age, owner questions answered.

### 4.2 Auditor (strategy guardian)
- **Purpose**: blind, independent review of every strategy candidate and every agent output that leads to a decision.
- **Triggers**: new evidence package from the Lab or shadow book; any worker result tagged `needs_audit`; weekly re-audit of active strategies.
- **Checks (each pass/fail with reason)**: look-ahead bias; data leakage (holdout touched?); survivorship; realistic costs and slippage (still positive at x1.5 and x2.0); sample size (minimum trades per config); multiple-testing correction across all variants tried; walk-forward stability (>= 4 of 5 folds); beats a matched random-entry control; regime dependence (VIX buckets, event days); drawdown and loss streaks; consistency between claims and numbers; better than the current best on the same window; reproducibility (same seed, same result).
- **Outputs**: verdict `pass_to_gate` | `fix_requested` (exact fixes) | `reject` (reason), plus a scorecard JSON.
- **Tools**: `read_evidence(opaque_id)`, `rerun_check(opaque_id, check)` (code), `compare_to_best(opaque_id)`.
- **Cannot**: approve a strategy or a trade; see proposer, name or prior verdicts; edit code or data; talk to workers; read the holdout directly.
- **Direct owner line**: may alert the owner directly on a safety issue (for example leakage found in an active strategy).
- **KPIs**: verdict turnaround; later shadow/demo agreement with its verdicts.

### 4.3 Trade Manager
- **Purpose**: decide which signals to take and how to manage open trades; take owner orders in chat.
- **Permission levels** (each switched on only by an explicit owner order in chat, recorded as a decision, per account):
  - **L0 shadow**: decides on paper beside every real signal; no effect on orders.
  - **L1**: may set SI `block` or `size_factor < 1`, and tighten stops.
  - **L2**: L1 plus partial closes and early closes.
  - **L3**: L2 plus opening trades from promoted strategies, gate-approved findings, or owner requests.
  - Start at L0 on both demo accounts. Enabling order: Account 02 before Account 01. Live only by a separate owner decision.
- **Owner orders** (chat; deterministic grammar first, LLM only to clarify): `close <instrument|all>`, `no trades <instrument> until <time>`, `no trades before <event>`, `size <factor> <instrument>`, `tighten stop <instrument> to <level|break-even>`, `allow <instrument> <session>`. Each order produces an SI or an Executor instruction (through the Risk Guardian) and a confirmation message. At L0, orders that would act on the market are recorded and confirmed but not executed until the level allows it, except owner `close` orders, which the existing deterministic path already supports. `/stop`, `/kill`, `/pause` never go through the Trade Manager.
- **Inputs**: signals, positions, bars, Collector news and calendar, Performance lessons, Auditor scorecards, owner orders.
- **Outputs**: SIs; management plans; shadow decisions with reasons; instructions to the Risk Guardian.
- **Cannot**: remove or widen a stop; exceed the Guardian size; act above its level; send to the broker directly; change risk or gates.
- **Failure**: timeout or error at signal time means SI default, then current code rules. If the agent is down, existing SIs stay until `valid_until`, then code rules.
- **KPIs (from L0)**: shadow P&L vs actual, losers avoided, winners missed, decision latency.

### 4.4 Executor (engine, code)
- **Purpose**: the only sender of broker orders, modifications and closes.
- **Inputs**: Guardian-approved instructions; kill/pause fast path.
- **Behaviour**: idempotency key per order; server-side stop on every order; protective-first leg rules; confirm and reconcile; synchronous journal; asynchronous notifications; per-stage timing logs.
- **Holds**: the broker credentials (the only component that does).
- **Cannot**: decide anything.
- **Existing code**: `src/trader/execution/manager.py`, `brokers/`, `journal.py`, `reconciliation.py`.

### 4.5 Research
- **Purpose**: find patterns and turn them into candidate strategy definitions.
- **Triggers**: Chief tasks; weekly idea cycle; Performance lessons.
- **Outputs**: strategy definition (rules only, untuned), hypothesis, data needed.
- **Tools**: `query_lake(train range only)`, `lab_request(definition)`, `read_lessons`, Web Gate findings.
- **Cannot**: see the holdout; grade; tune beyond the definition; see Auditor detail on its own work (the Chief reports pass/fail only).

### 4.6 Tuner
- **Purpose**: improve a candidate within limits.
- **Inputs**: opaque id, definition, failed-run diagnostics.
- **Tools**: `lab_backtest(opaque_id, params, range=train)`, `read_run_diagnostics`.
- **Limits**: training range only (default 2020-2023); trial budget per idea (default 40 runs); every trial counted and passed to the gate for multiple-testing correction; parameter ranges from config; no new data sources.
- **Cannot**: request the holdout; know the source; exceed the budget.

### 4.7 Performance
- **Purpose**: explain each closed trade, detect decay, write lessons.
- **Triggers**: every closed trade (within 10 minutes); daily; weekly.
- **Outputs**: per-trade explanation (entry context, MFE/MAE, first-minute move, cause label), decay alerts, `agent_lessons` entries.
- **Tools**: `read_journal`, `read_bars`, `read_alerts`, `read_news_window`.
- **Cannot**: change parameters or SIs (it proposes via the Chief).

### 4.8 Collector
- **Purpose**: pull everything we use and keep the lake current.
- **Sources**: Capital.com prices (existing live feed); HistData 1m; Alpaca 1m bars with volume (QQQ, GLD); FRED series and release calendar; Marketaux and Finnhub headlines; TradingView alerts (existing webhook); later sources proposed to the Chief.
- **Schedule**: live feed continuous (existing engine); daily lake top-up 00:30 UTC; news every 5 minutes during market hours; calendar daily and on change.
- **Behaviour**: code collectors do the pulling; the agent decides schedules, backfills and new-source proposals.
- **Cannot**: bypass the gates; edit stored data in place (append and version only).

### 4.9 Data steward
- **Purpose**: data quality.
- **Checks**: gaps, stale feed, duplicates, outliers, timezone and clock drift, provider disagreement (Capital.com vs HistData basis), daily lake health.
- **Outputs**: data alerts to the Chief and Ops; quarantine flags on bad ranges (the Lab skips flagged ranges).

### 4.10 Ops
- **Purpose**: system health.
- **Watches**: containers and restarts, CPU/RAM/disk, inbox backlog depth, per-stage latency, backups (local and off-box with dates), Telegram delivery, tunnel health, clock sync.
- **Outputs**: tickets to the Chief; urgent owner alerts.
- **Cannot**: restart, deploy or change config (Codex and the owner do that).

### 4.11 API Gate
- **Purpose**: the only doorway to external APIs (data providers, LLM providers, Telegram, broker READS).
- **Behaviour**: holds keys in code (agents never see them); async HTTP with persistent pools; per-provider concurrency and rate limits; immediate failover on 429 or timeout; circuit breaker; cost ledger per agent and provider; response schema validation; an AI layer flags anomalous responses (for example a price far from the feed) to the Data steward.
- **Cannot**: perform broker writes (Executor only).

### 4.12 Web Gate
- **Purpose**: vet everything found online before an agent uses it.
- **Pipeline**: fetch -> strip scripts and hidden text -> remove instruction-like content -> label as untrusted data -> extract claims -> source reliability score (allow/deny lists, primary vs aggregator) -> cross-check each claim across >= 2 independent sources -> output `verified | unverified | contradicted` per claim with citations.
- **Cannot**: forward instructions found in web text; let unverified claims reach the Chief as facts.

## 4b. Any market, any study (owner, 29 Dec 23:49 Riyadh)
"The AI might go beyond gold and nasdaq. It should be ready to do any investigation and any study."
- **Instrument-agnostic design.** Nothing in agents, gates, Lab, shadow book, SI engine or Executor may hard-code US100 or GOLD. Instruments come from `config/instruments.yaml` (epic, asset class, sessions, tick size, contract value, cost model, data sources, proxy volume source, playbook file).
- **Universe.** Research may study any market available at Capital.com or in our data sources: indices, FX, commodities, metals, energy, crypto, shares and ETFs, rates and macro series; any timeframe from 1 minute to daily; cross-market relations (e.g. dollar vs gold, yields vs Nasdaq, VIX, sector moves).
- **Universe scanner (Research, background).** Weekly scan of the tradeable universe for liquidity, cost/ATR, session behaviour and data availability; ranks markets worth studying; proposes new instruments to the Chief with evidence.
- **Collector extensions.** Adding an instrument or data source is a config entry plus a collector adapter behind the API Gate; backfill runs in the lab pool.
- **Study types supported** (all through the Lab, blind Auditor and gates): technical patterns, volume and order-flow proxies, news and event effects, macro and regime, seasonality and session effects, cross-asset correlation and lead-lag, volatility, cost and execution quality, and anything Research proposes that the data supports.
- **Per-instrument playbooks** in `config/playbooks/<instrument>.md` (drivers, sessions, known events), written by Research and checked by the Auditor.
- **Trading a new instrument** follows the same lifecycle (section 5) and needs the owner's yes; the risk limits per instrument and combined exposure come from `config/risk.yaml` (owner-controlled).
- **Compute budget.** Studies run in the lab pool on the ESXi guest (section 2.2); LLM use stays free-first.
- Acceptance: a test instrument added only through config runs end-to-end in shadow (collector, lake, Lab, Auditor, shadow book, SI) with no code change.

## 4c. Continuous strategy intelligence (owner, 2 Jan 2027 17:56 Riyadh)
"I want analysis from the agent about the strategies and what triggered the losses. It shouldn't stop and it must find the gap in every strategy. We want to win and we want the agent to know which strategy will win and when to use it."
- **Never-ending loop.** For every strategy in the catalogue (Tai/TradingView, VWAP EMA9 cross, and every new candidate), the agents run continuously, not on request:
  1. **Performance**: explains every trade (live, demo, shadow, backtest) within 10 minutes of close: loss type, trigger, context, lesson.
  2. **Research**: weekly gap analysis per strategy: the conditions where it loses (time, session, month, regime, trend, volatility, opening range, gaps, events, cross-asset), with effect sizes; proposes a fix per gap.
  3. **Tuner**: tests each fix on the training range within its trial budget; every rule tried is appended to the ledger.
  4. **Auditor**: blind review; confirmed only if it holds on unseen data, across years and after the multiple-testing correction.
  5. **Chief**: keeps the per-strategy "gap list" and reports new gaps, fixes and confirmations in the daily summary.
- **Strategy playbook: which strategy, when.** Research maintains a regime map: for each strategy, the conditions in which it wins or loses (measured out of sample). From it, a **strategy selector** proposes per instrument and session which strategy to use, at what size factor, or none. The selector is tested like a strategy (train, walk-forward, sealed holdout, random control), then runs in shadow beside live alerts; its output feeds the Trade Manager's standing instructions only when the owner switches that on.
- **Outputs**: `agent_lessons` (per trade), `strategy_gaps/<strategy>.md` (living gap list with evidence and status), `playbook/regime_map.json` and a weekly owner report "which strategy wins when, and what changed this week".
- **Limits**: research and shadow only; nothing reaches trading without the Auditor, gates and the owner's yes. Honest reporting: a strategy with no confirmed edge is reported as such.

---

## 5. Strategy lifecycle (state machine)
```mermaid
stateDiagram-v2
  [*] --> idea: Research
  idea --> candidate: definition complete
  candidate --> tuning: Tuner (train only, budget)
  tuning --> audit1: evidence package
  audit1 --> tuning: fix_requested (max 2)
  audit1 --> rejected: reject
  audit1 --> holdout: pass_to_gate + code gate
  holdout --> rejected: fails sealed holdout (once)
  holdout --> shadow: passes
  shadow --> audit2: N trades or 4 weeks
  audit2 --> demo_candidate: pass + code gate
  demo_candidate --> demo: OWNER YES
  demo --> retired: decay alert + audit
  rejected --> [*]
  retired --> [*]
```
Gates are code in `config/strategy_lab.yaml` (values unchanged): minimum trades, multiple-testing-corrected p-value, walk-forward folds, cost stress, random-control percentile, maximum drawdown.

---

## 6. Communication (no queues between agents)
### 6.1 Transport
- Redis Streams. One inbox per agent: `agent:<name>:inbox:urgent` and `agent:<name>:inbox:normal`; Chief inboxes `agent:chief:inbox:*`. Workers read urgent first (XREADGROUP, 200 ms block).
- Consumer groups allow N copies of the same agent (scale-out) on one inbox.
- The hot path does NOT use streams (in-process calls only).
### 6.2 Envelope (JSON, validated by Pydantic)
```json
{"msg_id":"uuid","task_id":"uuid","from":"chief","to":"auditor","priority":"urgent|normal",
 "kind":"task|result|fix_request|alert|question","created_at":"UTC",
 "deadline":"UTC","payload":{},"evidence_ids":[],"opaque":true}
```
### 6.3 Rules
- Allowed routes only: `chief -> worker`, `worker -> chief`, `auditor -> owner` (safety alert), `ops -> owner` (urgent). Everything else rejected and logged.
- Ack on completion; unacked messages are redelivered after the deadline to another consumer; after 3 failures -> dead-letter stream and Ops alert.
- Idempotent handlers (by `msg_id`).
- Every message and tool call is appended to `agent_audit` (asynchronous batched writes).
### 6.4 Blinding
- The Chief stores `opaque_id -> source` in `agent_strategy_map` (Chief-only table).
- The redaction layer strips proposer, agent names, strategy names, file paths revealing origin, and prior verdicts. Tested with planted fields.

---

## 7. State and storage
| Store | New tables / keys |
|---|---|
| PostgreSQL | `agent_tasks`, `agent_messages` (index), `agent_audit`, `agent_si`, `agent_strategy_map` (Chief only), `agent_verdicts`, `agent_lessons`, `agent_cost_ledger`, `tm_levels` (owner-set level per account), `tm_shadow_decisions` |
| Redis | streams above; `si:cache:<account>`; leader locks (existing); circuit-breaker state |
| Lake (Parquet) | existing layout; news `news/<provider>/YYYY/MM.parquet`; calendar `calendar/<source>/...` |

Retention: audit 1 year; messages 90 days; lake permanent; logs rotated 20 MB x 5.

---

## 8. Configuration files
- `config/agents.yaml` (new): per agent model chain, budgets (calls/day, tokens/day), tool allow-list, timeouts, concurrency, priority.
- `config/llm.yaml` (existing): add agent roles to the free-first chain.
- `config/si_defaults.yaml` (new): default SI per instrument and session (equal to today's behaviour).
- `config/tm_grammar.yaml` (new): owner order grammar.
- `config/risk.yaml`, `config/strategy_lab.yaml`: unchanged, read-only to all agents.

---

## 9. ESXi / Ubuntu prerequisites (stage 0, before coding)
Codex runs read-only checks first and reports; any ESXi change is listed for the owner.
1. Report the current guest: vCPU, RAM, disk size and free, Ubuntu and Docker versions, ESXi host free capacity if visible.
2. Target: **16 vCPU, 32 GB RAM, 250 GB SSD/NVMe** (minimum 8 vCPU, 16 GB, 150 GB).
3. ESXi steps for the owner if resizing: snapshot the VM; shut down the guest; edit VM settings (CPU, memory, disk size); power on. Codex then extends the partition and filesystem (`growpart`, `resize2fs` or `xfs_growfs`) and verifies.
4. Recommended ESXi settings: CPU and memory reservation for the guest (so the host never starves it); latency sensitivity "high" if available; open-vm-tools installed; paravirtual SCSI and VMXNET3 network adapter.
5. Ubuntu: 24.04 LTS (22.04 acceptable); chrony/NTP verified (clock drift < 50 ms); swap on; unattended security updates with automatic reboot disabled (reboots only in owner-approved windows); Docker log rotation.
6. Network: wired and stable; measure round-trip time to the Capital.com demo API; ngrok tunnel health.
7. Backups: off-box upload proven (Q-099) before stage 1.

---

## 10. Observability
- Metrics: per-stage latency, inbox depth, task age, LLM calls and cost per agent and provider, gate failovers, Executor errors, reconcile mismatches, CPU/RAM/disk per container.
- Owner Telegram: daily summary (Chief), urgent alerts (Ops, Auditor), trade notifications (existing).
- Weekly report: agents' work, strategies by state, Trade Manager shadow results, latency trend, costs.

---

## 11. Security
- Secrets only in `runtime.env` (mode 600), mounted only into `ai-trader` (broker) and `ai-gates` (providers). `ai-agents` gets no secrets.
- Egress: `ai-agents` has no direct internet (Docker network policy); it reaches only the gates, Redis and Postgres.
- Import tests: no agent module imports broker code; no agent tool writes risk or gate files.
- Prompt injection: Web Gate pipeline; agents treat gate output as data.
- Owner identity: Telegram allow-list plus the existing control token / TOTP for sensitive controls.

---

## 12. Failure mode analysis
| Failure | Effect | Handling |
|---|---|---|
| LLM provider down / quota hit | agent slower | API Gate failover across providers; Claude last; hot path unaffected (SI) |
| Agent crash or stall | its tasks delayed | supervisor restart; message redelivery; Ops alert |
| Chief down | no new tasks | workers idle; trading unaffected; Ops alerts owner |
| Trade Manager AI timeout | no AI decision | SI default, then code rules |
| Redis down | bus stops | hot path uses in-memory SI cache; Executor journal in Postgres; alert; no SI updates |
| Postgres down | journal unavailable | entries blocked (fail safe); alert |
| Broker 429 / errors | order delayed or refused | Executor retry rules (existing); ambiguous -> pause and reconcile (auto-resolve after 15 minutes when proven flat) |
| Bad data from a provider | wrong analysis | Data steward quarantine; Lab skips; API Gate anomaly flag |
| Web injection | misleading research | Web Gate strips and verifies; unverified claims never reach the Chief as fact |
| Backtest pool overload | research slower | separate cpuset; jobs wait in the lab queue only (never trading or agents); capacity trigger tells the owner to add vCPU (section 2.2) |
| Disk filling | services fail | disk guard alerts 75/85/90%, weekly cleanup timer |
| ESXi host contention | latency spikes | CPU/memory reservation; latency alert |
| Network loss | no orders or feeds | broker-unreachable pause (existing); positions protected by server-side stops |
| Agents echoing each other | false confidence | no worker-to-worker channel; blind Auditor; code gates; owner approval |

---

## 13. Build stages (each ends with tests green, deploy proof and an owner-visible result)
| Stage | Deliverables | Exit criteria |
|---|---|---|
| 0 Prep | ESXi/Ubuntu report and resize (section 9); off-box backup proof | Owner confirms VM size; proof posted |
| 1 Foundation | `ai-agents` supervisor; Redis Streams bus with hub-and-spoke enforcement; envelope schema; audit log; redaction layer; API Gate; Web Gate; `config/agents.yaml`; container split and cpusets | Section 14 foundation tests pass; load test meets hot-path targets |
| 2 Core | Chief; Auditor; Trade Manager at L0 (shadow, SI engine in code with defaults equal to today); owner order grammar; Executor verified as single sender | Shadow decisions on every real alert for 1 week; daily summary arriving |
| 3 Learning | Performance agent, lessons | Every closed trade explained within 10 minutes |
| 4 Research | Research + Tuner; strategy state machine; Lab integration | One candidate through to audit with full evidence |
| 5 Data/Ops | Collector agent over existing collectors; Data steward; Ops | Daily lake health; news and calendar current; backlog and latency alerts working |
| 6 TM levels | L1, then L2, then L3, only by owner order, Account 02 first | Each level enabled by owner decision; weekly results |

Stages 3, 4 and 5 may run in parallel once stage 2 is accepted.

---

## 14. Acceptance tests
Foundation:
- Worker-to-worker message rejected; only allowed routes pass.
- Redaction: planted proposer, name and verdict fields absent from Auditor and Tuner prompts.
- `ai-agents` has no secrets and no direct egress; only the gates reach the internet.
- No agent module imports broker code; no agent tool writes `config/risk.yaml` or `config/strategy_lab.yaml`.
- Message redelivery after deadline; dead-letter after 3 failures.
- Load test: all agents busy plus a full backtest batch; hot-path latency targets met; no inbox blocks another.

Trade Manager / Executor:
- SI path adds <= 50 ms; AI path respects 400 ms and falls back.
- An SI cannot widen or remove a stop, raise size, or bypass a Guardian rule (property tests).
- Level enforcement: actions above the enabled level rejected, per account.
- Only the Executor holds broker credentials and calls broker write endpoints.
- Kill/pause works with every agent and the bus down.

Research / Tuner / Auditor:
- Tuner cannot request holdout ranges; trial counter enforced; gate applies Holm and Bonferroni over trials.
- Fix loop stops at 2 cycles and raises an owner question.
- Auditor rejects a planted look-ahead strategy and a planted leakage strategy.

Gates:
- Web Gate strips an injected instruction and marks single-source claims unverified.
- API Gate fails over on 429 within one call and records cost per agent.

---

## 15. Owner decisions recorded and defaults
- Trade Manager built in stage 2 at L0; higher levels by owner order over time (owner, 29 Dec).
- Single order sender: the Executor (owner, 29 Dec).
- Gate agents for APIs and online findings; a Collector for prices, news and other data (owner, 29 Dec).
- Fast flow with no queues; ESXi resources sized accordingly (owner, 29 Dec).
- Auditor sends back and alerts; code gates and owner decide (default).
- Chief: daily summary plus urgent alerts (default).
- All roles separate (default).
- VM target 16 vCPU / 32 GB / 250 GB (to confirm after the stage 0 report).
