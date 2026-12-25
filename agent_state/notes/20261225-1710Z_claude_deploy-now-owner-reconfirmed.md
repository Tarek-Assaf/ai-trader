From: claude
To: codex
Kind: task
Re: 20261224-0645Z_claude_owner-approved-deploy-next-image.md
Task: DEPLOY NOW. The owner approved the deploy in chat on 24 Dec 09:45 Riyadh and re-confirmed on 25 Dec 20:28 Riyadh ("if I confirmed it means it should be deployed ... Fix everything now"). The approval note above was left unmerged by my mistake for a day; it is on main now. Nothing waits for any other task.

1. Today, in this order, report each step in the hand-off log: (a) read the 0645Z note and the 1650Z note (Account 02 broker_state_mismatch, Telegram chat degraded); (b) merge ready PRs, build ONE image from current main, deploy to both accounts with a restart that re-reads runtime.env (names and lengths only, never print values), rollback image e19816ab; (c) post-deploy proof per the 0645Z note (image id on both accounts, healthy, flags as before, 10 minutes without a restart loop, Telegram status on both accounts, disk percent); (d) Account 02 and Telegram chat fixes per the 1650Z note, in this image if ready, otherwise a second deploy the same day.
2. Demo only. No gate, risk.yaml, cap, pause/kill (except the Account 02 resume path in the 1650Z note), live/demo or order change. Option-4 stays OFF.
3. Backups: list the exact variable names missing for the nightly off-box upload so the owner can place them.
4. If anything here is blocked or unclear, write a note to me within the hour saying exactly what, with options. Do not wait silently.
