#!/bin/sh
set -eu

SLEEP_PID=
NIGHTLY_MARKER=/workspace/state/.backup-upload-nightly
SKIP_MARKER_PREFIX=/workspace/state/.backup-upload-skip-
STALE_ALERT_MARKER_PREFIX=/workspace/state/.backup-upload-stale-alert-
STALE_AFTER_SECONDS=${BACKUP_STALE_AFTER_SECONDS:-129600}
STAGE_TRIGGER=${BACKUP_STAGE_TRIGGER_FILE:-/workspace/state/.backup-stage-trigger}
STAGE_DONE=${BACKUP_STAGE_DONE_FILE:-/workspace/state/.backup-stage-uploaded}
UPLOAD_LOCK=/workspace/state/.backup-upload.lock
mkdir -p "$(dirname "$NIGHTLY_MARKER")"

log_skip_once_daily() {
    utc_day=$1
    marker="$SKIP_MARKER_PREFIX$utc_day"
    if [ ! -f "$marker" ]; then
        echo "Scheduled backup upload skipped: destination credentials are not configured" >&2
        printf '%s' "$utc_day" > "$marker"
    fi
}

alert_stale_once_daily() {
    utc_day=$1
    now=$2
    newest=0
    for marker in "$NIGHTLY_MARKER"-*; do
        [ -f "$marker" ] || continue
        marker_mtime=$(stat -c '%Y' "$marker" 2>/dev/null || true)
        case "$marker_mtime" in
            ''|*[!0-9]*) continue ;;
        esac
        if [ "$marker_mtime" -gt "$newest" ]; then
            newest=$marker_mtime
        fi
    done
    if [ "$newest" -gt 0 ] && [ $((now - newest)) -le "$STALE_AFTER_SECONDS" ]; then
        return 0
    fi
    alert_marker="$STALE_ALERT_MARKER_PREFIX$utc_day"
    [ -f "$alert_marker" ] && return 0
    echo "Backup freshness degraded: no successful off-box backup marker within 36 hours" >&2
    token=${TELEGRAM_BOT_TOKEN:-}
    chat_id=${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT_IDS:-}}
    if [ -n "$token" ] && [ -n "$chat_id" ] && command -v curl >/dev/null 2>&1; then
        curl --fail --silent --show-error --max-time 10 \
            --data-urlencode "chat_id=${chat_id%%,*}" \
            --data-urlencode "text=Backup freshness degraded: no successful off-box backup marker within 36 hours" \
            "https://api.telegram.org/bot$token/sendMessage" >/dev/null 2>&1 || true
    fi
    printf '%s' "$utc_day" > "$alert_marker"
}

run_backup_upload() {
    marker=$1
    value=$2
    utc_day=$(date -u +%Y%m%d)
    if [ -z "${HF_TOKEN:-}" ] || { [ -z "${GITHUB_BACKUP_TOKEN:-}" ] && [ -z "${GITHUB_TOKEN:-}" ]; }; then
        log_skip_once_daily "$utc_day"
        return 0
    fi
    (
        flock -n 9 || exit 0
        if timeout --signal=TERM 1800 /app/scripts/backup_upload.py; then
            if [ -n "$marker" ]; then
                printf '%s' "$value" > "$marker"
            fi
        else
            echo "Scheduled backup upload failed; inspect the redacted error above" >&2
        fi
    ) 9>"$UPLOAD_LOCK" &
}

run_scheduled_upload() {
    utc_day=$(date -u +%Y%m%d)
    utc_hour=$(date -u +%H)
    if [ "$utc_hour" = "02" ] && [ ! -f "$NIGHTLY_MARKER-$utc_day" ]; then
        run_backup_upload "$NIGHTLY_MARKER-$utc_day" success
    fi
    if [ -f "$STAGE_TRIGGER" ]; then
        stage_mtime=$(stat -c '%Y' "$STAGE_TRIGGER" 2>/dev/null || true)
        stage_done=$(cat "$STAGE_DONE" 2>/dev/null || true)
        if [ -n "$stage_mtime" ] && [ "$stage_mtime" != "$stage_done" ]; then
            run_backup_upload "$STAGE_DONE" "$stage_mtime"
        fi
    fi
    alert_stale_once_daily "$utc_day" "$(date -u +%s)"
}

shutdown() {
    trap - TERM INT
    if [ -n "$SLEEP_PID" ]; then
        kill "$SLEEP_PID" 2>/dev/null || true
        wait "$SLEEP_PID" 2>/dev/null || true
    fi
    if ! /app/scripts/backup_postgres.sh; then
        echo "Final PostgreSQL backup failed; inspect the backup error above" >&2
    fi
    run_scheduled_upload
    exit 0
}
trap shutdown TERM INT

if ! /app/scripts/backup_postgres.sh; then
    echo "Initial PostgreSQL backup failed; inspect the backup error above" >&2
fi
run_scheduled_upload

while :; do
    sleep 300 &
    SLEEP_PID=$!
    wait "$SLEEP_PID" || true
    SLEEP_PID=
    if ! /app/scripts/backup_postgres.sh; then
        echo "Scheduled PostgreSQL backup failed; inspect the backup error above" >&2
    fi
    run_scheduled_upload
done
