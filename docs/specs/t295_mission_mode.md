# T-295 Mission mode

The owner gives the discovery agent a research goal from Telegram.

## Commands (owner chat only, answered by code, never by a model)
- `/discover <goal>`: start a mission (8 to 300 characters). A running mission is replaced and the reply says so.
- `/discover` or `/discover status`: goal, state, cycles, strategies tested, closest or passing result.
- `/discover stop`: end the mission. Research continues without a goal. Trading is not affected.
- A text that begins with a safety word (stop, kill, pause, halt, resume, flatten, close, panic, emergency) followed by more words never becomes a goal.

## Behaviour
- The board is `mission.json` in the discovery state directory (`DISCOVERY_STATE_DIR`), written under a file lock by the bot and the discovery process.
- A cycle takes the goal as it stood when the cycle began. The planner and researcher requests carry `owner_goal`. The grammar, markets, timeframes, Strategy Lab and gates are unchanged.
- The goal does not steer the data miner or the mutations; they continue between and during model cycles (D-094).
- The first Gate 1 pass in a mission cycle, from any origin and whether or not it matches the goal wording, ends the mission and sends one Telegram summary. A mission stopped or replaced during a cycle is not changed by it.
- Nothing is traded or promoted. Holdout figures appear in the owner's summary only, never in a prompt.

## Not included
Paper-trading a passing strategy automatically (the optional later step in T-295).

## Acceptance
`tests/unit/test_discovery_mission.py` passes in CI; the diff gives the discovery package no broker, order, risk, gate or control access; `config/` is unchanged.
