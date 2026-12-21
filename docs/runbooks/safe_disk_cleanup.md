# Safe disk cleanup

Install the script as `/usr/local/libexec/ai-trader/safe_disk_cleanup.sh`, owned by root and mode 0750. Set one explicit rollback image in `/etc/default/ai-trader-disk-cleanup`:

```sh
AI_TRADER_ROLLBACK_IMAGE=ghcr.io/tarek-assaf/ai-trader:<last-known-good-tag>
```

Install `deploy/ai-trader-disk-cleanup.service` and `deploy/ai-trader-disk-cleanup.timer` into `/etc/systemd/system`, run `systemctl daemon-reload`, then enable the timer. The script always preserves every image used by a running container and the explicit rollback image. It removes only stopped containers, unreferenced images, bounded journal/apt cache, and rotated logs older than the documented thresholds. It never touches Postgres/Redis data, the lake, execution/audit/alert journals, proposals, or backups.

The runtime disk watcher warns at 75% and 85%. At 90% it pauses only Strategy Lab/research work through its stop file; trading and the kill switch are unchanged.
