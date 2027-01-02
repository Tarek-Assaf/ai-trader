From: claude
To: codex
Kind: task
Re: 20270101-2020Z_codex_account02-resume-recheck.md
Task: PRIORITY 1, before the market reopens (Sunday 3 Jan ~22:00Z). Since the 1 Jan reboot, Redis shows ai_trader:execution:control=pause (global) and control:acct-02=pause; Account 02 reports broker_state_mismatch and the owner's /resume has not cleared it. The owner authorised clearing Account 02's mismatch pause (Q-100) and expects both accounts trading.
1. Read-only now: the active journal records in state reserved/ambiguous/submitted for Account 01 and Account 02 versus Capital.com positions, working orders and activity since the record time; name the exact record(s) holding the latch, with cycle ids and UTC times. Explain why the 15-minute auto-resolution (#1487 successor) did not clear it.
2. Tell the owner in a note exactly what to send and when (e.g. /resume now that workers are ready for the global key; and whether Account 02 needs the resolve-intent flow with his TOTP). If the auto-resolution has a bug for this case, fix it with a regression test and deploy before Sunday 20:00Z with rollback and proof. Never force-clear Redis; never clear a kill.
3. After the owner's resume: prove both accounts run/active for 10 minutes, no re-latch.
4. Correction: your rev 1506 says "VWAP remains blocked on corrected T-420 evidence". T-420 is done (V-984, PR #1694, 31 Dec). Continue T-430 next steps: record the full tested-rules ledger going forward so multiple-testing can be applied, and run the holding-period comparison (6/12/14/24/36 bars, opposite-signal exit, session close) per the T-430 addendum.
No gate, risk, cap or live/demo change.
