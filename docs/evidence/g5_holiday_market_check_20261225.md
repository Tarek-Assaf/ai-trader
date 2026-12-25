# G5 holiday/half-day market check — 2026-12-25

This is a read-only validation of the existing market-calendar behavior. No
holiday override was added to production configuration because the instrument
file explicitly requires owner-verified dates and the broker's
`snapshot.marketStatus` is authoritative.

## Static checks

- `config/instruments.yaml`: NAS100/US100 and XAUUSD/GOLD both have
  `source: broker_status_then_rules`, empty `holiday_dates` and
  `early_closes`, and an explicit note not to infer unverified dates.
- `tests/unit/test_market_hours.py`: the explicit 24/25 December fixture covers
  an early close on 24 December and a holiday on 25 December for both epic
  labels; the focused suite passed **8 tests**.
- The implementation applies a configured holiday/early-close override when
  present, otherwise uses broker status and opening hours without guessing.

## Active ESXi observation

At `2026-12-25T10:58:07Z`, read-only SSH to `192.168.255.1` returned healthy
paper/demo runtime on image `e19816abbacc2da9f6a0abbf292e433b3923c2b1` with
`market_status: CLOSED,CLOSED`, `expected_open: false`,
`feed_stalled: false`, `rejected_candles: 0`, and DB/Redis reachable. This is
consistent with the Christmas closure and does not justify a stale-feed alarm.

No timer, deployment, broker request, alert/order, credential, gate, risk,
spend, pause/kill or demo/live setting changed.

