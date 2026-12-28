from pathlib import Path

from scripts.timing_correlation import markdown, report

FIXTURE = Path(__file__).parents[1] / "fixtures" / "timing_correlation.log"


def test_report_pairs_explicit_entry_rows_and_separates_operations(tmp_path: Path) -> None:
    path = tmp_path / "trader.log"
    path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")

    result = report([str(path)])

    assert result["counts"] == {
        "paired_cycles": 1,
        "operations": 1,
        "unpaired_entry_rows": 2,
        "system_rows": 1,
        "errors": 1,
    }
    assert result["paired_cycles"][0]["cycle_id"] == "cycle-1"
    assert result["paired_cycles"][0]["receipt_to_entry_ms"] == 1200.0
    assert result["operations"][0]["operation_class"] == "protective_stop"
    assert result["system_rows"][0]["cycle_id"] == "system:snapshot_recovery"
    assert "unknown operation_class" in result["errors"][0]["error"]


def test_markdown_names_unpaired_and_system_rows(tmp_path: Path) -> None:
    path = tmp_path / "trader.log"
    path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")

    output = markdown(report([str(path)]))

    assert "## Entry cycles" in output
    assert "cycle-1-tp1" in output
    assert "## Non-entry operations" in output
    assert "protective_stop" in output
    assert "## Unpaired entry rows" in output
    assert "## System rows" in output
