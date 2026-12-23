import json
from pathlib import Path

from trader.reports.timing_harness import TimingHarness, daily_timing_section, nearest_rank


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
    entry = int(start + entry_ms * 1_000_000)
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


def test_t320_replays_seven_natural_cycle_timings_and_gate(tmp_path: Path) -> None:
    """The accepted seven-cycle sample must reproduce the published gate numbers.

    This is a fixture-only replay: it never calls a broker, sends an alert, or
    changes the execution path.  The values are the receipt-to-entry timings
    recorded on the active ESXi guest for the seven natural cycles documented
    in ``20261223-1505Z_codex_t320-stage-breakdown.md``.
    """

    entry_ms = (3747.1, 3819.6, 3933.8, 4087.9, 4141.0, 4144.8, 4564.1)
    path = tmp_path / "t320-seven-natural-cycles.jsonl"
    _write(
        path,
        [
            _record(
                f"natural-{index}",
                "account_01" if index % 2 else "account_02",
                index * 2_000_000_000,
                value,
            )
            for index, value in enumerate(entry_ms, start=1)
        ],
    )

    report = TimingHarness.from_jsonl(path).report()

    assert report["overall"]["sample_count"] == 7
    assert report["overall"]["median_receipt_to_entry_ms"] == 4087.9
    assert report["overall"]["p95_receipt_to_entry_ms"] == 4564.1
    assert report["verdict"] == "fail"
    assert report["overall"]["thresholds"] == {"median_ms": 1500.0, "p95_ms": 2500.0}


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


def test_cli_reads_rotated_and_current_files_for_mixed_accounts(tmp_path: Path, capsys) -> None:
    current = tmp_path / "stage.jsonl"
    rotated = tmp_path / "stage.jsonl.1"
    _write(current, [_record("current", "account_02", 2_000_000_000, 1000)])
    _write(rotated, [_record("rotated", "account_01", 0, 1200)])
    from trader.reports.timing_harness import main

    assert main([str(current), "--minimum-sample", "2"]) == 0
    output = capsys.readouterr().out
    assert "account_01" in output and "account_02" in output


def test_cli_returns_nonzero_for_insufficient_evidence(tmp_path: Path, capsys) -> None:
    current = tmp_path / "stage.jsonl"
    _write(current, [_record("only", "account_01", 0)])
    from trader.reports.timing_harness import main

    assert main([str(current), "--minimum-sample", "2"]) == 1
    assert "insufficient_evidence" in capsys.readouterr().out


def test_cli_writes_json_and_markdown_outputs(tmp_path: Path, capsys) -> None:
    current = tmp_path / "stage.jsonl"
    json_out = tmp_path / "report.json"
    markdown_out = tmp_path / "report.md"
    _write(current, [_record("c1", "account_01", 0), _record("c2", "account_02", 2_000_000_000)])
    from trader.reports.timing_harness import main

    assert (
        main([str(current), "--json-out", str(json_out), "--markdown-out", str(markdown_out)]) == 0
    )
    assert json.loads(json_out.read_text(encoding="utf-8"))["verdict"] == "pass"
    assert "Recorded timing harness" in markdown_out.read_text(encoding="utf-8")


def test_daily_timing_section_reports_fixture_metrics_and_files(tmp_path: Path) -> None:
    path = tmp_path / "timing.jsonl"
    _write(path, [_record("c1", "account_01", 0)])
    lines = daily_timing_section([path], minimum_sample=1)
    assert lines[0] == "Verdict: pass"
    assert "Files read:" in lines[1]
    assert "account_01: n=1" in "\n".join(lines)


def test_daily_timing_section_is_explicit_when_no_natural_alert(tmp_path: Path) -> None:
    lines = daily_timing_section([tmp_path / "missing.jsonl"])
    assert lines[0] == "Verdict: insufficient_evidence"
    assert lines[-2] == "Per-account: insufficient evidence"
