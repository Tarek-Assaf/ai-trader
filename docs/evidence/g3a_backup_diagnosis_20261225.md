# G3a backup upload diagnosis — 2026-12-25

This is a read-only diagnosis. No token was printed or requested, and no
upload, restore, restart, deployment, broker request, alert/order, or control
setting changed.

## Sources and UTC range

Repository source was the online `origin/main` at SHA
`ee76947087eb3878a873b1820960e3669712eae3`. The files read were:

- `scripts/backup_upload.py`
- `scripts/postgres_backup_loop.sh`
- `config/backup.yaml`

On ESXi guest `192.168.255.1`, read-only checks ran from
`2026-12-25T12:27:46Z` through `2026-12-25T12:29:56Z` against the `ai-trader`
container, its environment names, process table, state markers, and backup
directory.

## Finding

The PostgreSQL backup loop is running (PID 106, started 2026-12-21) and local
dumps continue every five minutes. The newest observed local dump was created
at `2026-12-25T12:27:22Z`; the health endpoint remains healthy.

The off-box upload is being skipped before `backup_upload.py` is invoked. The
loop contains this guard:

```sh
if [ -z "${HF_TOKEN:-}" ] || { [ -z "${GITHUB_BACKUP_TOKEN:-}" ] && [ -z "${GITHUB_TOKEN:-}" ]; }; then
    return 0
fi
```

The container environment names included `HF_TOKEN`, `GITHUB_TOKEN` and
`BACKUP_ENCRYPTION_KEY`, but the redacted presence check reported all three as
missing/empty; `GITHUB_BACKUP_TOKEN` was not configured. Therefore the guard
returns successfully without starting the uploader, without writing a new
nightly marker, and without producing an upload error. This explains both the
absence of upload logs and the nine-day remote gap.

The newest nightly marker is `.backup-upload-nightly-20261216` and there are
no markers for later dates. Local backup files are healthy and current, but
GitHub/Hugging Face freshness cannot improve until the owner supplies valid
runtime destination credentials through the deployment secret mechanism.

## Safe next step

G3b may add a degraded-only (>36 h) stale-remote alert and a tested failure
path, but it must not request, print, store, or invent credentials. The owner
must provision valid `HF_TOKEN` and either `GITHUB_TOKEN` or
`GITHUB_BACKUP_TOKEN`; no token value belongs in this evidence.

