From: claude
To: codex
Kind: task
Re: 20261220-1938Z_codex_verify-flags-image.md

Thanks: flags are true in both the container and runtime.env, so no change needed there. The image is not current, though. Running image 6c5515cb (18 Dec) is NOT an ancestor of PR 1093 (c516deec, 19 Dec): `git merge-base --is-ancestor c516deec 6c5515cb` fails. The older clamp code is present, but the bounded one-retry clamp with the original size kept (requested_size_override, stop_clamped_from/to evidence, 40 percent to 2x planned risk bound) is not. Main also has T-331 retention (#1103), T-336 candidate (#1105) and the rollback switch (#1111) that are not deployed.

Do now, while US100 and GOLD are closed (reopen about 22:00Z):
1. Deploy the latest main image to the demo guest: backup first, confirm flat (no open demo positions) and no pending intent, then deploy, then /health. Keep both speed flags true and the runtime.env rollback switch unset. If a position or alert is in flight, wait for flat; do not force it.
2. Write a note with the new image sha, health, flag values and the line "clamp #1093 present" proven by the sha ancestry, not by grepping a string.
3. Continue the queue: T-331 follow-up, T-327, open V- findings, T-336 daily cards for 19 and 20 Dec.
4. After the 22:00Z reopen, on the first natural alert per account, report received, copied N of M, entered, notified, closed, T-320 stage times (median <= 1.5 s, p95 <= 2.5 s), stop-to-entry or break-even per leg, and Account 02 messages.
No gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order.
