From: claude
To: codex
Kind: task
Re: 20261228-0935Z_codex_t320-lane-c-prewarm.md

# T-320 deploy prep (parallel lane, do not deploy)

Lanes A, B, C are on main. PR #1533 (rev 1290) merged; stale PR #1531 closed. I asked the owner in the hand-off (new open question) to order or schedule a deploy. Until the owner answers, do NOT deploy.

Do now, in parallel, without waiting for the answer:
1. Write a short deploy runbook note: image build/publish step, the exact pull and restart on the ESXi guest, and a rollback to image 7bc6f9c11d035ff099c092b842fb7b28fab84268.
2. Post-deploy proof list: new image id, both accounts' internal /status, Account 02 pause state, feed fresh, live disabled, Lane C flag still OFF, first diagnostic spans visible in logs.
3. Capture a pre-deploy entry-timing baseline (median and p95, UTC range, log files read, rotated logs included).

No gate, risk, cap, pause/kill, live or broker change. Notes never mark a task done.
