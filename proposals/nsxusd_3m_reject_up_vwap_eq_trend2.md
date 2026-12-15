# NSXUSD 3m reject-up / VWAP-equals-trend2

Status: research proposal only. This is not an accepted, promoted, or executable trading strategy.

## Plain-language description

The study found a long-side New York afternoon event labelled `reject_up_vwap_eq_trend2` on NSXUSD 3-minute data. The selection used a time-based 108-minute exit. The result is promising in the supplied historical study, but it has no protective stop in the winning exit study and therefore must not be sent to execution.

## Declarative specification

```yaml
instrument: NSXUSD
timeframe: 3m
direction: long
session: New York afternoon
event: reject_up_vwap_eq_trend2
entry: event close (research price; no live order)
exit: time_108
stop: none in winning exit study (unsafe for execution)
cost_scenarios_points: [4.0, 6.0]
selection_years: [2020, 2021, 2022, 2023]
holdout_years: [2024, 2025]
```

## Human-only code sketch

```python
# Human review only; this sketch is intentionally not imported by core or execution.
if event == "reject_up_vwap_eq_trend2" and session == "New York afternoon":
    record_research_candidate(entry_close=close, exit_rule="time_108")
```

## Evidence pack

### Definition and data window

The event, session, instrument, timeframe, and 108-minute time exit are defined above. The selection window is 2020–2023; the holdout window is 2024–2025.

### Event counts

The row contains 185 selection trades and 105 holdout trades after the study filters. These are historical study rows, not broker orders.

### Reaction after cost versus control

The T-326 control study found only 0.0001–0.0003 walk-forward explained share and no positive event-study row after costs. No control result establishes a trading edge. The candidate therefore remains research-only.

### Per-year table (time_108)

| Cost | Year | Trades | Net | PF |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 2020 | — | 469.5790 | 1.9101 |
| 4 | 2021 | — | 392.4880 | 1.5124 |
| 4 | 2022 | — | 1295.5060 | 2.1179 |
| 4 | 2023 | — | 6.9680 | 1.0102 |
| 4 | total | 185 | 2164.5410 | 1.6922 |
| 6 | 2020 | — | 377.5790 | 1.6738 |
| 6 | 2021 | — | 284.4880 | 1.3486 |
| 6 | 2022 | — | 1203.5060 | 2.0005 |
| 6 | 2023 | — | -71.0320 | 0.9015 |
| 6 | total | 185 | 1794.5410 | 1.5437 |

The source report records yearly net/PF; it does not retain yearly trade counts, so those cells are intentionally shown as unavailable rather than invented.

### Selection-versus-holdout results

| Cost | Year | Net | PF |
| ---: | ---: | ---: | ---: |
| 4 | 2024 | 1312.9050 | 2.8503 |
| 4 | 2025 | 234.1860 | 1.6135 |
| 4 | total | 1547.0910 | 2.4177 |
| 6 | 2024 | 1162.9050 | 2.5072 |
| 6 | 2025 | 174.1860 | 1.4193 |
| 6 | total | 1337.0910 | 2.1264 |

### Cost sensitivity at 4 and 6 points

The tables above report both cost scenarios. The candidate remains positive in the aggregate holdout at both costs, but this is not an execution approval.

### Exit study result

The selected exit is `time_108`. The report explicitly notes that time exits have no stop-loss. No exit is enabled by this document.

### Drivers context

The row is a VWAP/trend equality rejection label. T-326's driver context did not establish a robust causal driver; price-only drivers were close to zero.

### Charts of example trades including losers

The retained study artifacts contain aggregate yearly results and excursion summaries, but no individual candle paths or winner/loser chart data. An aggregate net-by-year chart is represented below; individual examples are deliberately marked unavailable rather than fabricated.

```mermaid
xychart-beta
    title "Selection net by year (cost 4)"
    x-axis [2020, 2021, 2022, 2023]
    y-axis "Net" -100 --> 1400
    bar [469.579, 392.488, 1295.506, 6.968]
```

### What was not tested

- No live, demo, or paper order was placed from this proposal.
- No production strategy promotion or broker execution was attempted.
- No individual winner/loser chart can be reconstructed from retained data.
- No protective-stop variant, slippage model beyond the two cost scenarios, or post-holdout tuning was tested here.

### Verdict

Keep this candidate in the failed/experimental proposal store for human review. It is not a Gate 1 pass and must not alter risk, gates, pauses, kill settings, spend caps, or execution.

### Owner-accept pickup

Telegram Accept records the decision in the runtime volume at
`proposals/decisions.jsonl` and queues it in `proposals/pending_accepts.jsonl`.
The scheduled read-only VM check lists pending accepts; Codex then copies each
one into a GitHub `agent_state/notes/` PR for Claude's normal task/review flow.
This path never places an order and does not change risk, gates, pauses, kill
settings, spend caps, or demo/live mode.
