# T-279 / T-286 parity evidence

Generated 2026-12-01 from the ESXi runtime in paper/demo mode. This is a
read-only audit: no broker request that can place, modify, or close an order
was made, and no configuration, risk, gate, or lease was changed.

## Runtime and alert collection

The audit journals were read from the two runtime databases:

| database | TradingView `external_signal` rows | newest row (UTC) |
|---|---:|---|
| `trader` (Account 01) | 167 | 2026-12-01 01:06:03.860954+00:00 |
| `trader_02` (Account 02) | 59 | 2026-11-23 22:51:07.982484+00:00 |

The public API and Account 02 access log continued to return HTTP 200 for
TradingView POSTs on 2026-12-01, but those requests did not create
`external_signal` rows in `trader_02`. The Account 02 error log records the
same two GOLD alerts at 01:03:03 and 01:06:03 UTC as:

```
tradingview SELL alert -> NO_TRADE execution_paused queue_ms=0.7 alert_to_result_ms=1.6
tradingview SELL alert -> NO_TRADE execution_paused queue_ms=0.7 alert_to_result_ms=1.7
```

This is the decisive T-272 blocker: the alert reached the Account 02 HTTP
worker, but the worker was paused and did not persist or execute it. It is not
a missing TradingView delivery. Its health endpoint is HTTP 200, but the
Account 02 health payload has an empty `tai_demo` object while Account 01 has
per-epic counters. The startup log repeatedly records `runtime alert:
external_pause`; on 2026-11-30 it also recorded temporary Capital.com
dependency/guardian-unavailable errors. Account 02 therefore cannot be
declared proven until a genuine alert is accepted after its runtime is in RUN
and its execution dependencies are healthy.

### V-545 review follow-up (read-only)

The execution-control keys were read without changing either key:

| key | value |
|---|---|
| `ai_trader:execution:control` | absent |
| `ai_trader:execution:control:acct-02` | `pause` |

The first post-cutoff cause in Account 02's error log was `pnl_limit_daily` at
`2026-11-23T23:01:15Z`, followed by `broker reconciliation failed:
RuntimeError: pnl_limit_daily` and then `external_pause`. No `/pause` or `/stop`
audit event was found before that first pause. This is a durable Account 02
daily-loss latch, not a missing TradingView delivery or a startup-only failure;
the review instruction forbade clearing it during this audit.

The Account 02 pause record and current Redis value agree. The owner-controlled
resume path remains the only permitted way to clear it; no key, flag, database
row, or broker state was changed here.

## Native replay

The replay implementation is committed as
`scripts/t279_native_vs_alert_parity.py`. It is read-only, warms the full lake
before the comparison window, accepts an auditable JSONL audit export (or a
read-only SQLAlchemy URL), runs both `closed` and `forming` HTF modes, records
every unmatched alert's first failing gate and side-by-side gate inputs, and
lists every native signal without an alert. It also emits the largest mismatch
cause and a proposed fix marked **not applied**. No credentials are printed or
written.

The replay used the recorded Capital.com 1-minute lake, aggregated by the
existing `ThreeMinuteBarBuilder`, and the existing `TaiSignalProvider` in both
HTF modes. The replay covered the recent bar window available in the lake and
was run separately for US100 and GOLD. It did not call the broker.

| epic | HTF mode | replay window (UTC) | native signals |
|---|---|---|---:|
| US100 | `closed` | 2026-11-26 12:57 to 2026-12-01 03:30 | 1 (`2026-11-30 23:54 BUY`) |
| US100 | `forming` | 2026-11-26 13:00 to 2026-12-01 03:33 | 3 (`2026-11-30 15:09 SELL`, `22:54 SELL`, `23:45 BUY`) |
| GOLD | `closed` | 2026-11-27 12:00 to 2026-12-01 03:30 | 0 |
| GOLD | `forming` | 2026-11-27 12:03 to 2026-12-01 03:33 | 0 |

For the comparable US100 window (22 Account 01 alerts and no Account 02
alert-journal rows), zero alerts matched a same-direction native signal within
plus or minus one 3-minute bar in either mode. The two current GOLD alerts
(01:03 and 01:06 UTC) also had no native GOLD signal in either mode. This is
expected to be investigated, not silently “fixed”: runtime is configured with
`TAI_SIGNAL_SOURCE=tradingview`, so an external alert is the entry authority;
the native port is only a diagnostic comparator. The largest actionable
mismatch is therefore not a gate or price calculation—it is the Account 02
execution pause and missing Account 02 journal persistence.

## V-527 recorded evidence

V-527 is proven from recorded, genuine entries in the required window; no test
alert or order was created. On `2026-11-03T18:09:02Z`, shared cycle
`tai-tv-20261103T180902-GOLD` submitted a GOLD BUY at `3934.56` to both
databases. Account 01 used size `1.0` from its recorded start balance
`20987.63`; Account 02 used size `0.97` from its recorded start balance
`1000.0`, and its Telegram/audit text carries the `02 Abody's Account` label.
The same two-account evidence exists for US100 cycles, including
`tai-tv-20261123T225107-US100`; that is the last Account 02 entry before the
durable pause. This satisfies the recorded-data form of V-527 while a fresh
open-market observation remains blocked until the owner clears Account 02.

## Account 01 sanity check

At the check time both containers had restart count 0 and image
`0a0f32813b9ca09b1d3b4380925de253b7416f32`. `/health` and Account 02
`/health` returned 200; database and Redis were reachable, markets were
`TRADEABLE`, feed stale was false, last closed bars were fresh, and Capital.com
DNS resolved. The public TradingView endpoint returned GET 405, which is
expected for the POST-only route.

## Remaining tasks / disposition

- **T-272 / V-527:** recorded-data criterion proven above; a fresh live
  observation remains blocked by Account 02's owner-controlled pause.
- **T-278:** fixed in `src/trader/runtime/services.py`: when the runtime has
  its closed-trade ledger, report realized P&L is now the ledger's trade-result
  total for the requested period. Balance-baseline arithmetic remains only a
  compatibility fallback when no ledger is supplied. A unit test covers a
  balance top-up that must not appear as realized trading profit.
- **T-273:** Claude-owned, blocked on T-272; no 401/429 was observed in this
  read-only window.
- **T-274/T-275/T-276:** Claude-owned and still todo.
- **T-277:** Codex-owned but blocked on Claude's T-270 review.

## Verdict

The host/feed/broker connectivity is healthy. The two-account acceptance
criterion is **not met**: Account 01 receives and journals alerts, while
Account 02 acknowledges HTTP requests but remains `execution_paused`, does not
persist the corresponding signal rows, and has no active Tai counters in its
health payload. The next fix must target Account 02 runtime control/dependency
initialization and durable alert journaling; changing strategy gates or risk
values would not address this evidence.
