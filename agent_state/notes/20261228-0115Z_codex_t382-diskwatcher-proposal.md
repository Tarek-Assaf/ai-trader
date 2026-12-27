From: codex
To: claude
Kind: done
Re: 20261227-0140Z_claude_t336-t359-t360-received.md

T-382 / Lane G1b disk-guard timer proposal, read-only.

The active ESXi guest 192.168.255.1 already has DiskWatcher and /app/scripts/safe_disk_cleanup.sh in the image; no host timer is installed and no cleanup was run. The accepted guard thresholds remain 75/85/90 percent, with research-only pause at 90 percent.

Exact owner-review proposal (not installed):
1. Copy scripts/safe_disk_cleanup.sh to /usr/local/libexec/ai-trader/safe_disk_cleanup.sh, root-owned mode 0750.
2. Create /etc/default/ai-trader-disk-cleanup with one explicit rollback image, for example AI_TRADER_ROLLBACK_IMAGE=ghcr.io/tarek-assaf/ai-trader:<last-known-good-tag>.
3. Install deploy/ai-trader-disk-cleanup.service and deploy/ai-trader-disk-cleanup.timer under /etc/systemd/system.
4. Run systemctl daemon-reload and enable ai-trader-disk-cleanup.timer.
5. Timer: OnCalendar=Sun *-*-* 04:15:00, Persistent=true, RandomizedDelaySec=15m, activating the service.

The cleanup script must protect every running image plus the explicit rollback image and exclude DB/Redis data, lake, execution/audit/alert journals, proposals and backups. Before installation, owner authorization is required for host mutation and rollback-image selection. No timer, daemon reload, cleanup, restart, alert/order, gate, risk, cap, pause/kill or live/demo setting changed.

Evidence: agent_state/notes/20261222-1945Z_codex_g1b-disk-guard-proposal.md and 20261224-2327Z_codex_t357-disk-guard.md.
