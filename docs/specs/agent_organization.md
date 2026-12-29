# Spec: Agent organization (Chief, workers, Auditor)

Owner direction, 29 Dec 2026 (chat): "Agents do jobs. Chief takes a look at everything. Agents don't know the source of the strategy. Agents can't communicate so they can't work together and give us false ideas. Someone like a strategy guardian or auditor that can validate if it's working fine, if it's the best, any mistakes and more stuff."

Status: approved direction for design and build in stages. Starts after the open tasks in note 20261229-1010Z close. Nothing here changes `config/risk.yaml`, gates, AI caps, pause/kill or demo/live.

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
| **Research** | Find patterns and turn them into candidate strategies from the lake | Read the lake; request Strategy Lab runs; write proposals | Grade its own work; see holdout data |
| **Tuner** | Improve a candidate within limits (stops, filters, sessions, timeframes, exits) | Request backtests on the training range only; read why runs failed | See the holdout; exceed the trial budget; see the strategy source |
| **Performance** | Explain each closed trade (win and loss), detect strategy decay, write lessons | Read journal, bars, alerts; write lessons and decay alerts | Change parameters |
| **Data steward** | Watch feeds and the lake: gaps, stale or wrong data | Read feeds, lake health; raise data alerts | Edit data in place |
| **Ops** | Watch containers, disk, backups, latency | Read health, logs, metrics; open tickets | Restart, deploy, change config |
| **Trade Manager** (later stage) | Approve/skip signals and manage open trades | Propose entry, skip, tighten stop, partial close, close | Remove or widen a stop; exceed size or loss limits; bypass the code floor |

## 3. Testing and tuning limits
- Training range 2020-2023, holdout 2024-2025 sealed; only `lab/validator.py` reads the holdout, once per frozen candidate.
- Every variant the Tuner tries is counted; gates apply Holm and Bonferroni over the count (as T-413).
- Walk-forward: positive in at least 4 of 5 folds.
- Must beat a matched random-entry control (as T-381) and survive costs x1.5 and x2.0 (as T-412).
- Trial budget per idea (config, default 40 runs); then stop and report.
- Shadow book on live prices before any demo trade.

## 4. Fix loop
Auditor `fix_requested` -> Chief -> the owning agent -> new evidence -> Auditor again (blind, new opaque id). Maximum 2 fix cycles; on the third problem the Chief brings options and a recommendation to the owner.

## 5. Trade Manager (stage 5, owner decision required to switch on)
- The AI may be more careful than the code, never less. Code floor kept: stop on every trade (tighten only), size and loss limits, kill/pause without the LLM, time budget with fallback to current code rules.
- Rollout: shadow decisions beside live alerts -> compare over enough trades -> demo Account 02 -> both demo accounts. Switching on at any step needs the owner's explicit yes, recorded as a decision.

## 6. Build stages
1. Message bus with hub-and-spoke enforcement, audit log, opaque-id redaction layer, tests.
2. Chief + Auditor.
3. Performance.
4. Research + Tuner.
5. Data steward + Ops.
6. Trade Manager in shadow mode only.

## 7. Acceptance tests (each stage)
- Worker-to-worker message rejected; only Chief routes.
- Auditor/Tuner prompts contain no proposer, agent name or prior verdict (redaction test with planted fields).
- No agent module imports broker code; no agent tool writes risk/gate files (existing invariant tests extended).
- Tuner cannot request holdout ranges; trial counter enforced; multiple-testing correction applied at the gate.
- Fix loop stops at 2 cycles and raises an owner question.
- Kill/pause path works with all agents down.
- Free-first model chain with Claude last; caps unchanged.
