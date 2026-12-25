"""Static safety checks for the long-running backup loop safeguards."""

from pathlib import Path

SCRIPT = Path(__file__).parents[2] / "scripts" / "postgres_backup_loop.sh"


def test_backup_loop_logs_missing_credentials_once_and_alerts_stale_remote() -> None:
    source = SCRIPT.read_text(encoding="utf-8")

    assert "log_skip_once_daily" in source
    assert "Scheduled backup upload skipped: destination credentials are not configured" in source
    assert "SKIP_MARKER_PREFIX" in source
    assert "STALE_ALERT_MARKER_PREFIX" in source
    assert "STALE_AFTER_SECONDS=${BACKUP_STALE_AFTER_SECONDS:-129600}" in source
    assert "alert_stale_once_daily" in source
    assert (
        "Backup freshness degraded: no successful off-box backup marker within 36 hours" in source
    )
    assert "TELEGRAM_BOT_TOKEN" in source
    assert "TELEGRAM_CHAT_ID" in source


def test_backup_loop_alert_and_skip_messages_do_not_include_secret_values() -> None:
    source = SCRIPT.read_text(encoding="utf-8")

    skip_message = source.split('echo "Scheduled backup upload skipped', 1)[1]
    stale_message = source.split("text=Backup freshness degraded", 1)[1]
    assert "HF_TOKEN" not in skip_message.split('" >&2', 1)[0]
    assert "GITHUB_TOKEN" not in stale_message.split('"', 1)[0]
