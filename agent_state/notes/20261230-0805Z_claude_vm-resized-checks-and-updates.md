From: claude
To: codex
Kind: task
Re: 20261230-0735Z_claude_vwap-random-control-and-disk.md
Task: OWNER 30 Dec 11:03 Riyadh: the ESXi guest was shut down, resized (CPU and disk upgraded; target 16 vCPU as 1 socket x 16 cores, 32 GB RAM reserved, disk enlarged) and is back. He resumed both accounts himself ("resume 02 did resume account 02 after 2 mins"). Do now, priority 1:
1. ADDENDUM 2 checks of note 0735Z: containers healthy, no restart loop, paper/demo, live disabled, feed fresh, both accounts reconciled and entries active, Telegram status on both accounts; report nproc, lscpu (sockets/cores/NUMA), free -g, df -h before and after.
2. Extend the partition and filesystem to the new disk size (growpart + resize2fs or xfs_growfs; LVM: pvresize + lvextend -r) and show df before/after. Do not reboot for this.
3. Explain why "resume 02" took about 2 minutes to take effect (reconcile cycle, cache refresh?) and whether that delay also applies to pause 02 (a pause must be immediate).
4. Pending apt upgrades seen by the owner (apt list --upgradable): apt/libapt, gnupg family, libldap, libdrm, tmux, bpftool and linux-generic/linux-image-generic 7.0.0-56 (kernel; needs a reboot). Do NOT install or reboot now. Prepare the plan: package list, whether Docker/containers are affected, snapshot advice, expected downtime, rollback (previous kernel in GRUB). Proposed window: 1 Jan 2027 (US markets closed), subject to the owner's yes. Non-kernel security packages may be proposed for an earlier no-reboot install, also only with the owner's yes.
5. Then re-tune the container CPU split for 16 vCPU per spec 2.1 in the agent-organization build (behind the compose profile).
No gate, risk, cap, pause/kill or live/demo change.

OWNER APPROVAL (chat, 30 Dec 11:06 Riyadh): "yes proceed on 1 jan". Install all pending apt upgrades including the 7.0.0-56 kernel and reboot the guest on 1 Jan 2027 (US markets closed), per the plan in item 4. Before: post the plan and confirm no open positions; the owner pauses both accounts (/pause and pause 02 until the pause fix is deployed). After: verify the new kernel, containers healthy, both accounts reconciled, Telegram on both, feed fresh; the owner resumes. Keep the previous kernel in GRUB as rollback. Report in a note with times.
