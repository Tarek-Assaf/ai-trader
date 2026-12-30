From: claude
To: codex
Kind: task
Re: none
Task: PRIORITY 1 SAFETY BUG, owner report 30 Dec 10:57 Riyadh: after the owner sent /pause in Telegram, Account 01 status says entries paused but Account 02 says active. An owner pause must stop new entries on every account (or on exactly the account named, if the command names one). This is the same namespace family as the 28 Dec status bug (#1493).
1. Read-only first: show which store /pause wrote to (Redis key, file flag, journal row, per-account namespace), which store each account's worker and /status read, and the log lines for the 30 Dec pause on both accounts (UTC range). Confirm whether Account 02 actually would have accepted a new entry, not just displayed "active".
2. Fix: /pause, /resume, /stop and /kill apply to all configured accounts by default, each acknowledged per account in the Telegram reply ("Account 01: paused / Account 02: paused"); a per-account form (/pause acct02) may exist. Account workers must read the pause from their own namespace written by the command. Regression tests: pause from Telegram blocks a new entry on both accounts; status shows paused on both; resume clears both; kill reaches both; a failure to write one account's pause is reported as an error, not silently skipped.
3. Deploy the fix today as a priority change after my review. The owner is resizing the ESXi guest (16 vCPU) now; include the fix in the first deploy after the restart.
No change to risk.yaml, gates, caps, live/demo or the meaning of pause/kill other than making them reach every account.

ADDENDUM (owner 30 Dec 10:57): "i have to use pause 02 to make it paused." So /pause with no account currently acts on Account 01 only, and Account 02 needs "pause 02". Change the default: a bare /pause, /resume, /stop and /kill act on ALL accounts and confirm each; "pause 01" / "pause 02" stay as the per-account form. Same for status and P&L defaults (show all accounts). Tests as above.
