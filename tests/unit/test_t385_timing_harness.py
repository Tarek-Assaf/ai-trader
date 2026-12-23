import json
from pathlib import Path

from trader.reports.timing_harness import TimingHarness, nearest_rank


def _record(cycle: str, account: str, start: int, entry_ms: int = 1000) -> dict:
    names = [
        "webhook_receipt",
        "parse",
        "signal_handling",
        "sizing",
        "guardian_approval",
        "reservation",
        "protective_leg_submit",
        "broker_receipt_validation",
        "journal_write",
        "post_submit_verification",
        "telegram_send",
    ]
    stages = {
        name: {"monotonic_ns": start + index * 10_000_000} for index, name in enumerate(names)
    }
    entry = start + entry_ms * 1_000_000
    stages["broker_receipt_validation"]["monotonic_ns"] = entry
    stages["journal_write"]["monotonic_ns"] = entry + 10_000_000
    stages["post_submit_verification"]["monotonic_ns"] = entry + 20_000_000
    stages["telegram_send"]["monotonic_ns"] = entry + 30_000_000
    return {
        "cycle_id": cycle,
        "account_id": account,
        "receipt_utc": "2026-12-23T08:00:00+00:00",
        "stages": stages,
        "reduction_events": [],
    }


def _write(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def test_complete_two_account_metrics_and_markdown(tmp_path: Path) -> None:
    path = tmp_path / "timing.jsonl"
    _write(
        path,
        [_record("c1", "account_01", 0, 1000), _record("c2", "account_02", 2_000_000_000, 2200)],
    )
    report = TimingHarness.from_jsonl(path).report()
    assert report["verdict"] == "pass"
    assert report["overall"]["sample_count"] == 2
    assert "Per account" in TimingHarness.from_jsonl(path).markdown()


def test_nearest_rank_boundary_values() -> None:
    assert nearest_rank([1000.0, 1500.0], 0.5) == 1000.0
    assert nearest_rank([1000.0, 2500.0], 0.95) == 2500.0
    assert nearest_rank([], 0.95) is None


def test_missing_stage_is_insufficient_evidence(tmp_path: Path) -> None:
    row = _record("c1", "account_01", 0)
    del row["stages"]["broker_receipt_validation"]
    path = tmp_path / "timing.jsonl"
    _write(path, [row, _record("c2", "account_01", 2_000_000_000)])
    report = TimingHarness.from_jsonl(path).report()
    assert report["verdict"] == "insufficient_evidence"
    assert report["invalid_record_count"] == 1


def test_duplicate_first_wins_and_is_insufficient(tmp_path: Path) -> None:
    path = tmp_path / "timing.jsonl"
    _write(path, [_record("c1", "account_01", 0), _record("c1", "account_01", 2_000_000_000)])
    report = TimingHarness.from_jsonl(path).report()
    assert len(report["records"]) == 1
    assert report["duplicates"][0]["line"] == 2
    assert report["verdict"] == "insufficient_evidence"


def test_non_monotonic_clock_is_reported(tmp_path: Path) -> None:
    row = _record("c1", "account_01", 0)
    row["stages"]["sizing"]["monotonic_ns"] = 1
    row["stages"]["signal_handling"]["monotonic_ns"] = 2
    path = tmp_path / "timing.jsonl"
    _write(path, [row])
    report = TimingHarness.from_jsonl(path).report()
    assert report["errors"][0]["line"] == 1
    assert report["verdict"] == "insufficient_evidence"


def test_protective_leg_first_violation(tmp_path: Path) -> None:
    row = _record("c1", "account_01", 0)
    row["reduction_events"] = [{"monotonic_ns": 500_000_000, "kind": "reduction"}]
    path = tmp_path / "timing.jsonl"
    _write(path, [row, _record("c2", "account_01", 2_000_000_000)])
    report = TimingHarness.from_jsonl(path).report()
    assert report["records"][0]["protective_leg_order_violation"] is True
    assert report["verdict"] == "insufficient_evidence"


def test_secret_looking_fixture_field_is_rejected(tmp_path: Path) -> None:
    row = _record("c1", "account_01", 0)
    row["api_key"] = "do-not-accept"
    path = tmp_path / "timing.jsonl"
    _write(path, [row])
    report = TimingHarness.from_jsonl(path).report()
    assert "secret-looking" in report["errors"][0]["error"]


def test_malformed_jsonl_and_stable_output(tmp_path: Path) -> None:
    path = tmp_path / "timing.jsonl"
    path.write_text(json.dumps(_record("c1", "account_01", 0)) + "\n{bad\n", encoding="utf-8")
    harness = TimingHarness.from_jsonl(path)
    report = harness.report()
    assert report["errors"][0]["line"] == 2
    assert harness.markdown().endswith("\n")
