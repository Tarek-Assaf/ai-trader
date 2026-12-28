from pathlib import Path

from scripts.timing_log_sampler import report

FIXTURE = Path(__file__).parents[1] / "fixtures" / "timing_trader.log"


def test_report_reads_rotated_logs_and_deduplicates_cycles(tmp_path):
    (tmp_path / "trader.log").write_text(FIXTURE.read_text(), encoding="utf-8")
    (tmp_path / "trader.log.1").write_text(
        "2026-12-28T10:01:00Z cycle_id=fixture-2 alert_to_entry_ms=2000\n"
        "2026-12-28T10:02:00Z cycle_id=fixture-3 alert_to_entry_ms=3000\n",
        encoding="utf-8",
    )
    (tmp_path / "trader_02.log").write_text(
        "2026-12-28T10:03:00Z cycle_id=fixture-4 alert_to_entry_ms=4000\n"
        "2026-12-28T10:04:00Z cycle_id=fixture-4 alert_to_entry_ms=9999\n",
        encoding="utf-8",
    )

    result = report([str(tmp_path / "trader*.log*")])

    assert result["overall"] == {
        "sample_count": 4,
        "median_ms": 2000.0,
        "p95_ms": 4000.0,
        "min_ms": 1000.0,
        "max_ms": 4000.0,
    }
    assert result["accounts"]["account_01"]["sample_count"] == 3
    assert result["accounts"]["account_02"]["sample_count"] == 1
    assert len(result["duplicates"]) == 1
    assert result["utc_range"] == {
        "start": "2026-12-28T10:00:00.000Z",
        "end": "2026-12-28T10:03:00Z",
    }
    assert {Path(item["path"]).name for item in result["files"]} == {
        "trader.log",
        "trader.log.1",
        "trader_02.log",
    }



def test_report_parses_space_timestamp_used_by_trader_logs(tmp_path):
    (tmp_path / "trader.log").write_text(
        "2026-12-28 10:05:00,123 cycle_id=space-format alert_to_entry_ms=1500\n",
        encoding="utf-8",
    )

    result = report([str(tmp_path / "trader.log")])

    assert result["utc_range"] == {
        "start": "2026-12-28 10:05:00,123",
        "end": "2026-12-28 10:05:00,123",
    }
