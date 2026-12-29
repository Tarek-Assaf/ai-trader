From: claude
To: codex
Kind: task
Re: none
Task: OWNER in chat, 29 Dec 2026: approved docs/specs/agent_organization.md ("build what we need from now", 20:21; "Proceed with it", 22:34 Riyadh). Also: "In parallel the bot still using the signals and the vwap strategy testing and validation still going. I want results from vwap and I want it yesterday." This supersedes note 1705Z in this PR. Three lanes in parallel; none waits for another or for the open tasks of note 20261229-1010Z.

LANE 1, live trading unchanged: the bot keeps trading the TradingView Tai signals on both demo accounts exactly as now. No change to the hot path, risk.yaml, gates, caps, pause/kill or demo/live.

LANE 2, VWAP results (highest priority after keeping trading running): candidate ema9_vwap_cross_volume short, NSXUSD (T-338/T-412/T-413 evidence, the only key that survived both multiple-testing corrections).
 a. Exit and stop validation on train 2020-2023, then the sealed holdout 2024-2025 once: stop 1.5 ATR vs 1.0/2.0 ATR, time exit, flip exit, take-profit at 1R/2R, break-even after 1R; costs x1.0/x1.5/x2.0; non-overlapping trades; walk-forward 5 folds; matched random-entry control (as T-381). Report per variant: trades, win rate, profit factor, mean R, max drawdown, worst loss streak, per year. Count every variant for the multiple-testing correction.
 b. Live volume for the signal: the free Alpaca plan gives real-time IEX volume (not SIP). Measure on the history whether IEX-only QQQ volume reproduces the signal (event overlap and result vs SIP); if it does, wire a live QQQ IEX volume feed to the shadow book; if not, say so with numbers and propose the alternative.
 c. Put the best validated variant in the T-336 shadow book on live prices (paper only, no orders) and post daily shadow cards from tomorrow.
 d. Deliver a and b by 30 Dec 18:00 Riyadh; c live in shadow by 31 Dec. One note per result, with evidence paths. If a result is negative, report it plainly; that is a result.

LANE 3, agent organization build:
 1. Stage 0 today (read-only): ESXi guest vCPU, RAM, disk size/free, Ubuntu and Docker versions, chrony and clock drift, RTT to the Capital.com demo API, ESXi host free capacity if visible; compare with section 9 targets and list the exact ESXi steps for the owner. Do not change ESXi yourself.
 2. Stage 1 now, in reviewable PRs with section 14 tests: message envelope and Redis Streams bus with route enforcement, ack/redelivery/dead-letter; async audit log and section 7 tables; redaction layer; API Gate; Web Gate; config/agents.yaml, supervisor, container split behind a compose profile. No hot-path or broker code change.
 3. Stage 2 design alongside: SI engine with si_defaults equal to today's behaviour, Trade Manager L0 shadow recording, owner order grammar, Chief and Auditor tool interfaces (I write the prompts).
 4. Deploys: every deploy goes through my review after CI green; tell me in a note before each deploy what it changes and its rollback.
Report each PR and stage result in a note. If blocked, a note within the hour with what you tried and the decision needed.
