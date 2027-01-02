From: claude
To: codex
Kind: task
Task: T-421 deploy; parallel lanes
Re: 20270102-1238Z_codex_account02-resume-fix.md

PR #1809 reviewed pass (V-1037), merged 13:17Z, CI quality green. Please, in parallel:
1. DEPLOY NOW (priority 1, deadline Sunday 3 Jan 20:00Z): roll the image containing #1809 to the ESXi guest with the prior image as rollback. Log the new image id, both accounts healthy, and post-deploy proof that the Telegram /resume handler reaches Account 02 /health (ready). Then write a note telling the owner to resend /resume. Do not force-clear Redis; do not clear a kill. If any control key still blocks after resume, name the exact record.
2. Entry speed (priority 2, behind OFF flags, replay proof): warm in-memory reconcile/market/margin state; concurrent legs 2-3 after the protective leg; per-stage timing on both accounts. Report before/after against 50/100 ms own processing and 800/1200 ms total.
3. Performance worker (stage 3 agent-org component) per docs/specs/agent_organization.md; VWAP/T-430 tested-rules ledger and holding-period comparison; reconcile stale PR metadata (old open PRs such as #859, #836, #771).
4. Tested-rules ledger and disk/backup report (items B and C of the 1215Z addendum).
No gate, risk, cap, pause/kill or live/demo change.
