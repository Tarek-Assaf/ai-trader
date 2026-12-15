#!/bin/sh
set -eu

BACKUP_VOLUME="ai-trader-backup-$GITHUB_RUN_ID"
cleanup() {
    docker rm --force ai-trader-backup || true
    docker volume rm "$BACKUP_VOLUME" || true
}
docker volume create "$BACKUP_VOLUME" >/dev/null
trap cleanup EXIT

start_container() {
    docker run --detach --name ai-trader-backup --publish 8001:8000 \
        --env ROLE=all --env TRADING_MODE=paper --env BROKER_ENV=demo \
        --env LIVE_TRADING_ENABLED=false --volume "$BACKUP_VOLUME:/workspace" ai-trader:ci
    for attempt in $(seq 1 60); do
        if curl --fail --silent http://127.0.0.1:8001/health > /tmp/backup-health.json; then
            if grep --quiet '"status":"healthy"' /tmp/backup-health.json; then
                return 0
            fi
        fi
        sleep 2
    done
    cat /tmp/backup-health.json
    return 1
}

start_container
docker exec ai-trader-backup test -s /var/lib/ai-trader/pgdata/PG_VERSION

# Exercise the same per-account database path used by start_account_api.sh.  The
# worker launcher creates trader_02, while Alembic owns the schema and audit
# chain; keeping both steps here catches a backup drill that only covers the
# primary database.
ACCOUNT_DATABASE_URL=postgresql+psycopg://trader@127.0.0.1:5432/trader_02
docker exec --user trader ai-trader-backup createdb -h 127.0.0.1 -U trader trader_02
docker exec --user trader --workdir /app --env "DATABASE_URL=$ACCOUNT_DATABASE_URL" \
    ai-trader-backup alembic upgrade head >/dev/null

# A hard guest reset can leave the socket lock behind even when the data-dir
# postmaster PID file is clean.  Verify the startup script removes only this
# stale lock and brings the service back without losing the persistent volume.
docker exec --user trader ai-trader-backup sh -c 'printf 999999 > /var/run/postgresql/.s.PGSQL.5432.lock'
docker restart --time 120 ai-trader-backup >/dev/null
for attempt in $(seq 1 60); do
    if curl --fail --silent http://127.0.0.1:8001/health > /tmp/backup-health.json; then
        if grep --quiet '"status":"healthy"' /tmp/backup-health.json; then
            break
        fi
    fi
    sleep 2
done
grep --quiet '"status":"healthy"' /tmp/backup-health.json
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('11111111-1111-4111-8111-111111111111','restore_test',jsonb_build_object('marker','first')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('22222222-2222-4222-8222-222222222222',jsonb_build_object('marker','first'))"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','restore_test',jsonb_build_object('marker','account-first')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',jsonb_build_object('marker','account-first'))"
docker exec --user trader ai-trader-backup /app/scripts/backup_postgres.sh
# Restore one Account 02 dump into an isolated scratch database.  This is a
# bounded verification of the new retention backup path; production databases
# are never restored or overwritten by this drill.
ACCOUNT_DUMP=$(docker exec --user trader ai-trader-backup sh -c \
    'ls -1t /workspace/backups/accounts/02/trader_02-*.dump | head -n 1')
[ -n "$ACCOUNT_DUMP" ]
docker exec --user trader ai-trader-backup createdb -h 127.0.0.1 -U trader trader_02_restore
docker exec --user trader ai-trader-backup pg_restore -h 127.0.0.1 -U trader \
    --no-owner --no-privileges --dbname=trader_02_restore "$ACCOUNT_DUMP"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02_restore -Atqc \
    "SELECT count(*) FROM audit_log WHERE payload LIKE '%account-first%'" \
    | grep --quiet -x 1
docker exec --user trader ai-trader-backup sh -c 'for i in $(seq -w 1 50); do printf old > "/workspace/backups/trader-20000101T000000Z-test-$i.dump"; done'
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('33333333-3333-4333-8333-333333333333','restore_test',jsonb_build_object('marker','second')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('44444444-4444-4444-8444-444444444444',jsonb_build_object('marker','second'))"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('cccccccc-cccc-4ccc-8ccc-cccccccccccc','restore_test',jsonb_build_object('marker','account-second')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('dddddddd-dddd-4ddd-8ddd-dddddddddddd',jsonb_build_object('marker','account-second'))"
docker exec --user trader ai-trader-backup /app/scripts/backup_postgres.sh
test "$(docker exec ai-trader-backup sh -c 'find /workspace/backups -maxdepth 1 -name "trader-*.dump" | wc -l')" -eq 48
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('55555555-5555-4555-8555-555555555555','restore_test',jsonb_build_object('marker','shutdown')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('66666666-6666-4666-8666-666666666666',jsonb_build_object('marker','shutdown'))"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO audit_log (id,event_type,payload) VALUES ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee','restore_test',jsonb_build_object('marker','account-shutdown')::text)"
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -v ON_ERROR_STOP=1 \
    -c "INSERT INTO decisions (id,payload) VALUES ('ffffffff-ffff-4fff-8fff-ffffffffffff',jsonb_build_object('marker','account-shutdown'))"
docker exec --user trader ai-trader-backup sh -c 'printf corrupt > /workspace/backups/trader-99991231T235959Z-corrupt.dump'

# A graceful shutdown must create one final backup before PostgreSQL exits.
docker stop --time 120 ai-trader-backup
docker rm ai-trader-backup
start_container

docker exec ai-trader-backup test -s /var/lib/ai-trader/pgdata/PG_VERSION
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -Atqc \
    "SELECT count(*) FROM audit_log WHERE id IN ('11111111-1111-4111-8111-111111111111','33333333-3333-4333-8333-333333333333','55555555-5555-4555-8555-555555555555')" \
    | grep --quiet -x 3
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -Atqc \
    "SELECT count(*) FROM decisions WHERE id IN ('22222222-2222-4222-8222-222222222222','44444444-4444-4444-8444-444444444444','66666666-6666-4666-8666-666666666666')" \
    | grep --quiet -x 3
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader -Atqc "SELECT verify_audit_log()" \
    | grep --quiet -x t
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -Atqc \
    "SELECT count(*) FROM audit_log WHERE id IN ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','cccccccc-cccc-4ccc-8ccc-cccccccccccc','eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee')" \
    | grep --quiet -x 3
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -Atqc \
    "SELECT count(*) FROM decisions WHERE id IN ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','dddddddd-dddd-4ddd-8ddd-dddddddddddd','ffffffff-ffff-4fff-8fff-ffffffffffff')" \
    | grep --quiet -x 3
docker exec --user trader ai-trader-backup psql -h 127.0.0.1 -U trader -d trader_02 -Atqc "SELECT verify_audit_log()" \
    | grep --quiet -x t
test "$(docker exec ai-trader-backup sh -c 'find /workspace/backups -maxdepth 1 -name "trader-*.dump" | wc -l')" -le 48
