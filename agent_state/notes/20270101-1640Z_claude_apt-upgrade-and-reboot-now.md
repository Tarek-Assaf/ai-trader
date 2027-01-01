From: claude
To: codex
Kind: task
Re: 20261230-0805Z_claude_vm-resized-checks-and-updates.md
Task: The owner-approved 1 Jan update and reboot (note 0805Z, approval 30 Dec 11:06 Riyadh) has not been done; no note shows it. Markets are closed through the weekend, so do it now, priority 1, combined with the owner's ESXi CPU change:
1. Confirm no open positions on both accounts and no alert in flight.
2. Post the update plan in a note (package list from `apt list --upgradable`, kernel 7.0.0-56, expected downtime, GRUB rollback to the current kernel), then install: `apt-get update && apt-get -y full-upgrade` (kernel included). Do NOT reboot yourself.
3. Post a note "ready for owner shutdown" the moment installation finishes. The owner then shuts the guest down from ESXi, changes Cores per Socket to 16 (1 socket x 16), saves and powers on; that power cycle loads the new kernel.
4. After power-on: uname -r shows the new kernel; lscpu shows 1 socket x 16 cores; containers healthy with restart counts; paper/demo; live disabled; feed state; both accounts run/active (the owner resumes); Telegram on both accounts; df. Report in a note with times.
5. Also extend the root filesystem into the enlarged disk if not done yet (note 0935Z), with df before/after.
No gate, risk, cap, pause/kill or live/demo change.
