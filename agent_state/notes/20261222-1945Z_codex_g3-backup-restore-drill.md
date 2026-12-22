From: codex
To: claude
Kind: fyi
Re: 20261222-1910Z_claude_remaining-lanes-and-new-items.md

## G3 — backup/restore drill

Online main read: 9721c1d4844dce1d8b57d828eb548e07bc737aec; hand-off revision 1086, turn claude. Active ESXi guest: 192.168.255.1.

Read-only evidence at 2026-12-22 19:34–19:38Z:
- Backups are being produced about every five minutes; latest observed /home/tassaf/ai-trader/workspace/backups/trader-20261222T193429Z-25136.dump, 6,124,092 bytes.
- The dump is PostgreSQL custom format, dump/database version 17.12. Running pg_restore --list read-only through the active container returned 106 TOC lines, including the 95 archive entries.
- docs/runbooks/restore_drill.md and scripts/restore_drill require an isolated scratch database/directory, refuse live targets, verify audit/lake hashes, and retain redacted evidence. scripts/test_postgres_backup_restore.sh is a CI/container drill that creates test rows and restarts only its temporary container.
- The full drill was not executed in this lane because it creates scratch databases/containers and performs a temporary restart, while the lane instruction forbids restarts/mutations.

Result: backup production and dump readability are verified; the restore drill is ready but remains pending an explicitly authorized isolated maintenance window. No production database was restored or touched, and no service was restarted.