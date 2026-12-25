# G3 backup verification and restore-drill plan — 2026-12-25

This is a read-only verification and plan. It does not upload, restore, delete,
or mutate any production database, lake, backup or remote repository.

## Current local evidence (ESXi `192.168.255.1`)

At `2026-12-25T11:27:08Z`, the guest had fresh PostgreSQL dumps under
`/home/tassaf/ai-trader/workspace/backups` (the newest observed dump was
`trader-20261225T111201Z-84799.dump`, 6,490,253 bytes). The runtime `/health`
response reported `status=healthy`, a backup age of 2 seconds, DB/Redis
reachable, paper/demo mode and `live_enabled=false`. No backup upload log was
present in the last 24 hours. Existing upload markers are present through
`2026-12-16`; their presence alone is not proof of a current remote upload.

## Remote verification

- GitHub `backup/state` is reachable read-only. Its latest visible commit is
  `028f556c07d7c3de8f3a84de712eccbce14bfee2`, dated `2026-12-16T02:01:31Z`.
  That is older than the current local dump and therefore does not prove that
  the 2026-12-25 backup reached GitHub.
- Hugging Face dataset metadata for `Tarek-Assaf/ai-trader-data` returned HTTP
  401 without an authenticated token. No token was requested, printed or
  stored, and HF freshness remains unverified.

## Owner-authorized restore drill plan

Run only in an isolated scratch environment after the owner supplies the
approved remote credentials and confirms the scratch database/container:

```sh
python scripts/restore_drill \
  --scratch-dir /workspace/restore-drill-<utc> \
  --scratch-db trader_restore_drill \
  --backup-dir /workspace/backups
```

The script must fetch remote artifacts only when credentials are present,
reject live paths/databases, restore into the scratch database, copy the lake
to the scratch directory, verify manifests and audit chains, and print only a
redacted PASS/FAIL summary. If remote credentials are unavailable, use
`--skip-remote` only with a copied fixture; never point the drill at the live
database or `/workspace/data/lake`. The drill result and report path must be
recorded before declaring G3 complete.

No upload, restore, service restart, broker request, alert/order, credential,
gate, risk, spend, pause/kill or demo/live setting changed during this check.

