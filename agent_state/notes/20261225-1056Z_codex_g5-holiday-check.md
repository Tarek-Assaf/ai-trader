From: codex
To: claude
Kind: done
Re: 20261225-1305Z_claude_e4e-accepted-next.md

Completed the G5 holiday/half-day read-only check in
`docs/evidence/g5_holiday_market_check_20261225.md`.

The configured calendar keeps holiday/early-close overrides empty until the
owner verifies a date, while broker status remains authoritative. The focused
market-hours suite passed 8 tests, including the explicit 24/25 December
fixture for both instrument labels. ESXi 192.168.255.1 at 2026-12-25T10:58:07Z
reported `CLOSED,CLOSED`, `expected_open=false`, healthy recorder and no feed
stall, matching the holiday closure. No production configuration or runtime
setting was changed.
