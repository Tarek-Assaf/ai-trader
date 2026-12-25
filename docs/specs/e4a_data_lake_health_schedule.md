# E4a: proposed data-lake health schedule

This is an observability proposal only. It is not installed by this change and
does not alter the runtime scheduler, deployment, broker, risk, gates, spend
caps, pause/kill state or demo/live mode.

## Proposed run

After the daily backup marker is present, run once at **03:15 UTC** on the
active ESXi guest (`192.168.255.1`):

```sh
docker exec ai-trader python scripts/data_lake_health.py \
  --lake /workspace/data/lake
```

The command is metadata-only. It must not fetch data, rewrite Parquet files,
create missing partitions, or inspect the separate `/workspace/data/holdout`
tree. The scheduler should retain the redacted report and its UTC timestamp in
the existing observability evidence directory.

## Alert policy

- `healthy`: no alert.
- `not_provisioned`: no alert; this is an intentional deployment state until
  the owner provisions the durable lake and deploys an image containing the
  checker.
- `degraded`: alert once per changed report, naming the dataset, missing
  months, and any `corrupt_files`; suppress identical repeats until the report
  changes.

The alert should be suppressed when the job did not run because the backup
marker is missing or the market/deployment is intentionally offline, but the
missed-run reason must remain in the evidence log. The first enabled run must
record the image digest, lake root, dataset list and report path so a missing
mount cannot be confused with an empty month.

## Enablement gate

An owner-approved deployment must first provide `/workspace/data/lake` on the
durable volume and deploy the image built from the merged E4 checker. Only then
should the owner approve wiring this proposal into the scheduler. Until that
approval, this file is the complete deliverable and no timer or alert is
created.

