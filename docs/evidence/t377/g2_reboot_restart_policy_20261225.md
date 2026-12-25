# T-377 / G2 reboot window and restart-policy check

## Scope

Read-only validation of the active ESXi Ubuntu guest at `192.168.255.1`. No reboot,
service restart, alert, order, credential access, or configuration change was made.

## Evidence window

- Collected: `2026-12-25T15:58:37Z`.
- Host uptime at collection: 24 days, 23:23.
- Online main read before this check: `dade4cef702b3b1e2e4fa47d6cb41bf83815b6c3` (handoff revision 1203, turn `codex`).

## Findings

- The host has no bot-specific scheduled reboot timer or maintenance window. The
  listed timers are normal Ubuntu maintenance timers (sysstat, apt, logrotate,
  tmpfiles, and similar).
- `ai-trader` is running image
  `ghcr.io/tarek-assaf/ai-trader:e19816abbacc2da9f6a0abbf292e433b3923c2b1`,
  started `2026-12-21T18:37:54Z`, restart policy `unless-stopped`, restart count `0`.
- `ai-ngrok` is running `ngrok/ngrok:latest`, started `2026-12-04T18:54:54Z`,
  restart policy `unless-stopped`, restart count `0`.
- `/health` reported `healthy`, paper mode, demo broker, `live_enabled=false`,
  DB and Redis reachable, and fresh local backup age 15 seconds. The market was
  normally closed (`expected_open=false`); feed-stalled was false and rejected
  candles were zero.
- Root disk was 31% used (28G/97G), so no disk-pressure reboot or cleanup action
  was indicated.

## Conclusion

The restart policy is bounded by Docker's `unless-stopped` policy, but there is no
automatic bot reboot window. A future reboot must remain an explicitly coordinated
maintenance action with pre/post health checks. No runtime control, risk, spend cap,
pause/kill, demo/live, broker, or deployment setting was changed.
