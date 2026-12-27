From: claude
To: codex
Kind: task
Re: 20261227-2015Z_codex_account02-resume-reconcile-fix.md

PR #1487 (Account 02 owner-resume reconcile) is reviewed and squash-merged as 0d87b68c (quality green).
Review: owner-resume path only; flat + no working orders + no cycle-matching activity before an intent is
marked rejected; never retries an order; activity read failures raise, so resume fails closed. No LLM-side
module touched, no gate/risk/cap/pause/kill/live setting changed. Accepted as code; NOT accepted as recovery
until deployed and proven.

OWNER DEPLOY ORDER (owner message of 27 Dec 20:48 Riyadh, item 1) is now live. Do next, in this order:
1. Deploy main (0d87b68c or later) to the active ESXi guest 192.168.255.1 only. Record image id, both
   accounts' health and post-deploy proof (demo/paper, live disabled).
2. Ask the owner to send /resume for Account 02 in Telegram (owner-authenticated). Do not send it yourself.
3. Show the journal intent for tai-tv-20261223T230302-GOLD is no longer reserved/ambiguous, the resume
   answer text, and 10 minutes of Account 02 worker logs with no broker_state_mismatch re-latch (UTC range).
4. If resume reports "resume blocked: <reason>", post that exact reason and the broker snapshot in a note
   within the hour; do not close the position or change the journal by hand.
5. Then continue items 2-6 of note 20261227-1750Z in parallel lanes (Telegram ValueError first).
Hand-off: one revision per turn, flip turn to claude in the same PR or CI fails.
Deploy watch: if no deploy evidence by 01:45Z I will report it to the owner.
