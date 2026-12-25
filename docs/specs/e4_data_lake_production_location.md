# E4d: production data-lake location and image boundary

This note records the intended production placement of the research lake. It is
documentation only; it does not create a directory, mount a volume, pull an
image, or restart the ESXi guest.

## Canonical location

The production lake root is `/workspace/data/lake` on the durable `/workspace`
volume. The application default is `WORKSPACE_ROOT=/workspace`, and
`DATA_LAKE_DIR` may override the root when the deployment explicitly supplies
it. Capital.com recorder partitions are written below
`{lake_root}/{symbol}/1m_capital/{year}/{month}.parquet`; the research loaders,
yearboard and health checker use the same lake root. The holdout remains a
separate `/workspace/data/holdout` tree and must never be scanned by ordinary
lake health checks.

## Writer and retention boundary

The recorder worker (`src/trader/workers/recorder.py`) owns writes through
`ParquetCandleStore` (`src/trader/data/recorder.py`). It persists closed
Capital.com bid/ask 1-minute bars and spread data; readers and discovery jobs
only consume the existing files. The `/workspace` mount is the durable
boundary for the lake, backups, logs and runtime state. The container image may
contain code, but it must not be treated as the authoritative data store.

## Image/build boundary

`scripts/data_lake_health.py` and `src/trader/data/lake_health.py` first enter
an image built from the main commit that merged PR #1365 (squash commit
`b6379a2e`). The exact registry digest must be recorded from the successful
`publish-image` run; it is intentionally not guessed here. The active ESXi
image observed on 2026-12-25 (`e19816abbacc2da9f6a0abbf292e433b3923c2b1`) predates
that code and is therefore not evidence that the checker is available in
production. Deploying the newer image is a separate owner-authorized action.

## Provisioning and verification order

1. Attach or verify the durable `/workspace` volume on the ESXi deployment.
2. Verify `/workspace/data/lake` exists and is readable by the `trader` user;
   do not create synthetic Parquet files to satisfy the check.
3. Pull the first image produced from the PR #1365 merge and verify its image
   digest plus the presence of `scripts/data_lake_health.py`.
4. Run the checker read-only with `--lake /workspace/data/lake`, capture its
   JSON/Markdown evidence path, and only then consider a daily schedule.

If the path or volume is absent, the checker must report `not_provisioned`
rather than `degraded`; a schedule must suppress alerts for that state until
the owner deliberately provisions the lake. This rule prevents a missing
deployment artifact from being misreported as a data-quality incident.

