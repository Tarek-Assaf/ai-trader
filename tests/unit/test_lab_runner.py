"""Offline Strategy Lab job and HistData lake checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from trader.data.resample import Candle
from trader.lab import runner as runner_module
from trader.lab.engine import IndicatorCache, evaluate_entries
from trader.lab.ledger import ExperimentLedger, ExperimentRecord
from trader.lab.runner import (
    LabJobManager,
    LabRunner,
    LabRunResult,
    RunFileLock,
    cap_worker_count,
    coverage_report,
    load_histdata_candles,
    load_histdata_columns,
    prepare_holdout,
    read_memory_limit,
    strategy_lab_holdout_months,
    strategy_lab_max_training_years,
    tune_variants,
)
from trader.lab.seeds import seed_specs
from trader.lab.spec import IndicatorCondition, StopExit, StrategySpec, TargetExit
from trader.lab.validator import strategy_hash


def _write_bars(root, symbol: str = "NSXUSD") -> None:
    rows = []
    for minute in range(20):
        stamp = datetime(2024, 1, 1, tzinfo=UTC).replace(minute=minute)
        rows.append(
            {"ts_utc": stamp, "open": 1.0, "high": 2.0, "low": 1.0, "close": 1.5, "volume": 1.0}
        )
    path = root / symbol / "1m" / "2024" / "01.parquet"
    path.parent.mkdir(parents=True)
    pq.write_table(pa.Table.from_pylist(rows), path)


def test_histdata_coverage_and_resampling(tmp_path) -> None:
    _write_bars(tmp_path)
    report = coverage_report(tmp_path, "NSXUSD")
    assert report.months == 1
    assert report.first_bar is not None and report.last_bar is not None
    assert len(load_histdata_candles(tmp_path, "NSXUSD", 3)) == 6


def test_nsxusd_loader_falls_back_to_legacy_nas100_lake_path(tmp_path) -> None:
    _write_bars(tmp_path)
    canonical = tmp_path / "NSXUSD" / "1m" / "2024" / "01.parquet"
    legacy = tmp_path / "NAS100" / "1m_capital" / "2024" / "01.parquet"
    legacy.parent.mkdir(parents=True)
    canonical.rename(legacy)
    assert runner_module._parquet_files(tmp_path, "NSXUSD") == (legacy,)
    assert len(load_histdata_candles(tmp_path, "NSXUSD")) == 20


def test_columnar_loader_returns_read_only_numeric_arrays(tmp_path) -> None:
    _write_bars(tmp_path)
    series = load_histdata_columns(tmp_path, "NSXUSD")
    assert len(series) == 20
    assert not isinstance(series.opens[0], Candle)
    assert tuple(series.to_candles()) == load_histdata_candles(tmp_path, "NSXUSD")
    if hasattr(series.opens, "flags"):
        assert not series.opens.flags.writeable


def test_worker_cap_respects_small_fake_memory_limit() -> None:
    assert cap_worker_count(8, cpu_count=8, memory_limit_bytes=1024**3) == 1
    assert cap_worker_count(2, cpu_count=8, memory_limit_bytes=16 * 1024**3) == 2


def test_worker_cap_never_exceeds_four_on_large_pod() -> None:
    assert cap_worker_count(None, cpu_count=12, memory_limit_bytes=16 * 1024**3) == 4
    assert cap_worker_count(10, cpu_count=64, memory_limit_bytes=None) == 4


def test_run_file_lock_refuses_second_owner(tmp_path) -> None:
    path = tmp_path / "run.lock"
    first = RunFileLock(path)
    first.acquire()
    try:
        try:
            RunFileLock(path).acquire()
        except RuntimeError as exc:
            assert "already in progress" in str(exc)
        else:
            raise AssertionError("second owner must be refused")
    finally:
        first.release()


def test_run_file_lock_reclaims_dead_pid(tmp_path) -> None:
    path = tmp_path / "run.lock"
    path.write_text(json.dumps({"pid": 99999999, "started_at": "old"}), encoding="utf-8")
    lock = RunFileLock(path)
    lock.acquire()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["pid"] == os.getpid()
    finally:
        lock.release()


@pytest.mark.skipif(not Path("/proc/self/stat").exists(), reason="needs Linux /proc")
@pytest.mark.parametrize(
    "owner",
    [
        {"started_at": "2000-01-01T00:00:00+00:00"},  # written before ticks were recorded
        {"started_at": "2999-01-01T00:00:00+00:00", "process_start_ticks": -1},
    ],
)
def test_run_file_lock_reclaims_reused_pid(tmp_path, owner) -> None:
    """A restarted container reuses the PID of the run that left the lock behind."""
    path = tmp_path / "run.lock"
    path.write_text(json.dumps({"pid": os.getpid(), **owner}), encoding="utf-8")
    lock = RunFileLock(path)
    lock.acquire()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["process_start_ticks"] >= 0
    finally:
        lock.release()
    assert not path.exists()


def test_run_file_lock_keeps_older_format_lock_of_running_owner(tmp_path) -> None:
    path = tmp_path / "run.lock"
    path.write_text(
        json.dumps({"pid": os.getpid(), "started_at": datetime.now(UTC).isoformat()}),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="already in progress"):
        RunFileLock(path).acquire()


@pytest.mark.skipif(not Path("/proc/self/stat").exists(), reason="needs Linux /proc")
def test_run_file_lock_compares_start_ticks_of_another_live_process(tmp_path) -> None:
    """Same live PID: refused with the writer's start ticks, reclaimed with different ones."""
    path = tmp_path / "run.lock"
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        stat = Path(f"/proc/{child.pid}/stat").read_text(encoding="ascii")
        ticks = int(stat.rsplit(")", 1)[1].split()[19])
        owner = {"pid": child.pid, "started_at": datetime.now(UTC).isoformat()}
        path.write_text(json.dumps({**owner, "process_start_ticks": ticks}), encoding="utf-8")
        with pytest.raises(RuntimeError, match="already in progress"):
            RunFileLock(path).acquire()
        path.write_text(json.dumps({**owner, "process_start_ticks": ticks - 1}), encoding="utf-8")
        with RunFileLock(path):
            assert json.loads(path.read_text(encoding="utf-8"))["pid"] == os.getpid()
    finally:
        child.kill()
        child.wait()


def test_run_file_lock_reclaims_malformed_lock(tmp_path) -> None:
    path = tmp_path / "run.lock"
    path.write_text("not-json", encoding="utf-8")
    lock = RunFileLock(path)
    lock.acquire()
    try:
        assert json.loads(path.read_text(encoding="utf-8"))["pid"] == os.getpid()
    finally:
        lock.release()


def test_read_memory_limit_parses_cgroup_values(tmp_path) -> None:
    path = tmp_path / "memory.max"
    path.write_text("12345\n", encoding="ascii")
    assert read_memory_limit(path) == 12345
    path.write_text("max\n", encoding="ascii")
    assert read_memory_limit(path) is None


def test_histdata_coverage_reports_missing_month(tmp_path) -> None:
    for month in (1, 3):
        path = tmp_path / "NSXUSD" / "1m" / "2024" / f"{month:02}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(
            pa.Table.from_pylist(
                [
                    {
                        "ts_utc": datetime(2024, month, 1, tzinfo=UTC),
                        "open": 1.0,
                        "high": 2.0,
                        "low": 0.0,
                        "close": 1.0,
                        "volume": 1.0,
                    }
                ]
            ),
            path,
        )
    assert coverage_report(tmp_path, "NSXUSD").gaps == 1


def test_seed_library_and_tuning_are_bounded_and_deterministic() -> None:
    seed, spec = seed_specs("XAUUSD", 5)[0]
    assert seed.source == "textbook"
    first = [item.model_dump(mode="json") for item in tune_variants(spec, limit=8)]
    second = [item.model_dump(mode="json") for item in tune_variants(spec, limit=8)]
    assert first == second
    assert len(first) <= 8


def test_all_textbook_seeds_fire_on_a_trending_fixture() -> None:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    candles = []
    price = 100.0
    for index in range(300):
        price += 0.05 if index % 20 else -0.2
        candles.append(
            Candle(
                start + timedelta(minutes=index),
                price,
                price + 0.3,
                price - 0.3,
                price,
                1.0,
                ("XAUUSD", "histdata"),
            )
        )
    assert all(evaluate_entries(spec, candles) for _, spec in seed_specs("XAUUSD", 1))


def test_prepare_holdout_copies_latest_months_and_runner_can_exclude_them(tmp_path) -> None:
    lake = tmp_path / "lake"
    for month in (1, 2, 3):
        path = lake / "XAUUSD" / "1m" / "2024" / f"{month:02}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [
            {
                "ts_utc": datetime(2024, month, 1, tzinfo=UTC),
                "open": 1.0,
                "high": 2.0,
                "low": 0.0,
                "close": 1.0,
                "volume": 1.0,
            }
        ]
        pq.write_table(pa.Table.from_pylist(rows), path)
    holdout = tmp_path / "holdout"
    copied = prepare_holdout(lake, holdout, instruments=("XAUUSD",), months=2)
    assert len(copied) == 2
    assert len(load_histdata_candles(lake, "XAUUSD", exclude_months={(2024, 2), (2024, 3)})) == 1
    assert set(prepare_holdout(lake, holdout, instruments=("XAUUSD",), months=2)) == set(copied)
    try:
        prepare_holdout(lake, holdout, instruments=("XAUUSD",), months=1)
    except ValueError as exc:
        assert "different month set" in str(exc)
    else:
        raise AssertionError("a second request must not shrink the sealed holdout")


class _SlowRunner:
    def run(self, *, instruments, stop_event=None):
        del instruments, stop_event
        time.sleep(0.15)
        now = datetime.now(UTC)
        return LabRunResult("test", now, now, (), (), ())


def test_lab_job_manager_rejects_concurrent_run() -> None:
    manager = LabJobManager(_SlowRunner())
    assert manager.handle("/lab run gold") == "Strategy Lab run started."
    assert manager.handle("/lab run gold") == "Strategy Lab: a run is already in progress."
    manager._thread.join(timeout=2)  # noqa: SLF001 - deterministic fixture synchronization


def _runner_spec(instrument: str = "NSXUSD") -> StrategySpec:
    return StrategySpec(
        schema_version=1,
        instrument=instrument,
        direction="long",
        timeframe_minutes=1,
        entry_conditions=(IndicatorCondition(indicator="close", operator="gt", threshold=0.0),),
        exit_rules=(StopExit(kind="stop", distance=1.0), TargetExit(kind="target", distance=0.2)),
    )


def _write_holdout(root, instrument: str = "NSXUSD") -> None:
    rows = [
        {
            "ts_utc": datetime(2024, 2, 1, tzinfo=UTC),
            "open": 1.0,
            "high": 2.0,
            "low": 0.0,
            "close": 1.0,
            "volume": 1.0,
        }
    ]
    path = root / instrument / "1m" / "2024" / "02.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), path)


def test_runner_skips_and_ledgers_repeated_strategy_hash(tmp_path, monkeypatch) -> None:
    lake = tmp_path / "lake"
    holdout = tmp_path / "holdout"
    _write_bars(lake)
    _write_holdout(holdout)
    spec = _runner_spec()
    digest = strategy_hash(spec.model_dump(mode="json"))
    ledger = ExperimentLedger(
        [
            ExperimentRecord(
                digest,
                {"source": "previous"},
                datetime(2024, 1, 1, tzinfo=UTC),
                datetime(2024, 1, 1, tzinfo=UTC),
                {"verdict": "fail"},
            )
        ]
    )
    monkeypatch.setattr(LabRunner, "_candidates", lambda *args, **kwargs: [("seed:test", spec)])

    result = LabRunner(lake_root=lake, holdout_root=holdout, ledger=ledger).run(
        instruments=("NSXUSD",), timeframes=(1,), workers=1
    )

    assert len(result.attempts) == 1
    assert result.attempts[0].verdict == "skipped"
    assert result.attempts[0].reason == "duplicate_strategy_hash"
    assert any(
        record.strategy_hash == digest and record.metrics.get("verdict") == "skipped"
        for record in ledger.records()
    )


def test_runner_stop_file_preserves_partial_progress(tmp_path, monkeypatch) -> None:
    lake = tmp_path / "lake"
    holdout = tmp_path / "holdout"
    for instrument in ("NSXUSD", "XAUUSD"):
        _write_bars(lake, instrument)
        _write_holdout(holdout, instrument)
    stop_file = tmp_path / "stop"
    progress = tmp_path / "progress.json"

    def candidates(_runner, instrument, _timeframe, _sources, _candles):
        time.sleep(0.02)
        return [("seed:test", _runner_spec(instrument))]

    monkeypatch.setattr(LabRunner, "_candidates", candidates)
    monkeypatch.setattr(runner_module, "PROGRESS_HEARTBEAT_SECONDS", 0.005)

    def stop_after_first(self, *args, **kwargs):
        del self, args, kwargs
        stop_file.write_text("stop\n", encoding="utf-8")
        return ()

    monkeypatch.setattr("trader.lab.runner.ValidationPipeline.run", stop_after_first)
    result = LabRunner(lake_root=lake, holdout_root=holdout).run(
        instruments=("NSXUSD", "XAUUSD"),
        timeframes=(1,),
        workers=1,
        stop_file=stop_file,
        progress_path=progress,
    )

    assert len(result.attempts) == 1
    progress_payload = json.loads(progress.read_text(encoding="utf-8"))
    assert progress_payload["ideas_done"] == 1
    assert progress_payload["ideas_total"] == 2
    assert progress_payload["pid"] == os.getpid()
    assert progress_payload["started_at"]
    assert progress_payload["updated_at"]
    assert any(phase.startswith("loading:") for phase in progress_payload["phase_timings_seconds"])


def test_runner_results_stay_within_telegram_limit() -> None:
    now = datetime.now(UTC)
    from trader.lab.runner import LabAttempt

    rows = tuple(
        LabAttempt(f"strategy-{index:03d}", "NSXUSD", 1, "seed", "fail", "validation_failed")
        for index in range(200)
    )
    result = LabRunResult("run", now, now, rows, (), ())
    assert len(LabRunner.format_results(result)) < 4000


def test_holdout_months_are_read_from_strategy_lab_config(tmp_path) -> None:
    config = tmp_path / "strategy_lab.yaml"
    config.write_text("data:\n  holdout_months: 7\n", encoding="utf-8")
    assert strategy_lab_holdout_months(config) == 7


def test_loader_columns_match_reference_row_loader(tmp_path) -> None:
    _write_bars(tmp_path)
    path = tmp_path / "NSXUSD" / "1m" / "2024" / "01.parquet"
    table = pq.read_table(path)
    expected = tuple(
        Candle(
            ts_utc=row["ts_utc"],
            open=row["open"],
            high=row["high"],
            low=row["low"],
            close=row["close"],
            volume=row["volume"],
            series_key=("NSXUSD", "histdata"),
        )
        for row in table.to_pylist()
    )
    assert load_histdata_candles(tmp_path, "NSXUSD") == expected


def test_coverage_uses_parquet_metadata_and_matches_loaded_series(tmp_path) -> None:
    _write_bars(tmp_path)
    report = coverage_report(tmp_path, "NSXUSD")
    candles = load_histdata_candles(tmp_path, "NSXUSD")
    assert report.first_bar == candles[0].ts_utc
    assert report.last_bar == candles[-1].ts_utc


def test_series_cache_invalidates_for_lake_and_holdout_changes(tmp_path) -> None:
    lake = tmp_path / "lake"
    cache = tmp_path / "cache"
    _write_bars(lake)
    first = load_histdata_candles(lake, "NSXUSD", cache_root=cache)
    assert list(cache.glob("*.parquet"))
    path = lake / "NSXUSD" / "1m" / "2024" / "01.parquet"
    rows = pq.read_table(path).to_pylist()
    rows[0]["close"] = 99.0
    pq.write_table(pa.Table.from_pylist(rows), path)
    second = load_histdata_candles(lake, "NSXUSD", cache_root=cache)
    excluded = load_histdata_candles(lake, "NSXUSD", exclude_months={(2024, 1)}, cache_root=cache)
    assert first[0].close != second[0].close
    assert excluded == ()
    assert len(list(cache.glob("*.parquet"))) >= 3


def test_progress_records_phases_and_counts(tmp_path, monkeypatch) -> None:
    lake = tmp_path / "lake"
    holdout = tmp_path / "holdout"
    cache = tmp_path / "cache"
    progress = tmp_path / "progress.json"
    _write_bars(lake)
    _write_holdout(holdout)
    monkeypatch.setattr(LabRunner, "_candidates", lambda *args, **kwargs: [])
    LabRunner(lake_root=lake, holdout_root=holdout, cache_root=cache).run(
        instruments=("NSXUSD",), timeframes=(1,), progress_path=progress
    )
    payload = json.loads(progress.read_text(encoding="utf-8"))
    assert payload["phase"] == "done"
    assert {"loading", "done"}.issubset(payload["phase_timings_seconds"])
    assert payload["ideas_done"] == payload["ideas_total"] == 0
    assert "peak_rss_bytes" in payload
    assert payload["workers"] >= 1
    assert {"rss_bytes", "worker_pss_bytes"} <= payload.keys()
    assert {"cgroup_anon_bytes", "memory_current_bytes"} <= payload.keys()
    assert "memory_diagnostics" in payload


def test_max_training_years_is_configured(tmp_path) -> None:
    config = tmp_path / "strategy_lab.yaml"
    config.write_text("data:\n  max_training_years: all\n", encoding="utf-8")
    assert strategy_lab_max_training_years(config) is None


def test_indicator_cache_matches_direct_evaluation() -> None:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    candles = tuple(
        Candle(
            start + timedelta(minutes=index),
            100 + index * 0.1,
            101 + index * 0.1,
            99 + index * 0.1,
            100 + index * 0.1,
            1.0,
            ("XAUUSD", "histdata"),
        )
        for index in range(60)
    )
    spec = _runner_spec("XAUUSD")
    cache = IndicatorCache.from_candles(candles, spec.timeframe_minutes)
    assert evaluate_entries(spec, candles) == evaluate_entries(spec, candles, indicator_cache=cache)


def test_process_memory_diagnostics_returns_non_negative_integers() -> None:
    from trader.lab.runner import process_memory_diagnostics

    values = process_memory_diagnostics()
    assert set(values) == {
        "rss_bytes",
        "worker_pss_bytes",
        "cgroup_anon_bytes",
        "memory_current_bytes",
    }
    assert all(isinstance(item, int) and item >= 0 for item in values.values())


def test_walk_forward_sizes_fit_at_least_five_windows() -> None:
    from datetime import UTC, datetime, timedelta

    from trader.data.resample import Candle
    from trader.lab.backtest import walk_forward_splits
    from trader.lab.runner import walk_forward_sizes

    start = datetime(2024, 1, 1, tzinfo=UTC)
    for bars in (600, 5_000, 370_000):
        train, test, step = walk_forward_sizes(bars)
        candles = [
            Candle(start + timedelta(minutes=5 * index), 1.0, 1.0, 1.0, 1.0, 1.0, ("X",), 5)
            for index in range(min(bars, 5_000))
        ]
        if bars <= 5_000:
            assert (
                len(walk_forward_splits(candles, train_bars=train, test_bars=test, step_bars=step))
                >= 5
            )
        else:
            count, position = 0, 0
            while position + train + test <= bars:
                count += 1
                position += step
            assert count >= 5


def test_evaluation_batching_keeps_verdicts_and_rejects_bad_size(tmp_path, monkeypatch) -> None:
    lake = tmp_path / "lake"
    holdout = tmp_path / "holdout"
    _write_bars(lake)
    _write_holdout(holdout)
    base = _runner_spec()
    variants = [
        (f"seed:test{i}", base.model_copy(update={"name": f"batch-variant-{i}"})) for i in range(3)
    ]
    monkeypatch.setattr(LabRunner, "_candidates", lambda *args, **kwargs: variants)

    def run(batch: int | None) -> list[tuple[str, str, str]]:
        result = LabRunner(lake_root=lake, holdout_root=holdout, ledger=ExperimentLedger()).run(
            instruments=("NSXUSD",),
            timeframes=(1,),
            workers=1,
            force=True,
            evaluation_batch_size=batch,
        )
        return sorted((a.source, a.verdict, a.reason) for a in result.attempts)

    assert run(1) == run(None)
    with pytest.raises(ValueError, match="evaluation_batch_size"):
        run(0)


def test_gate_one_trial_count_includes_forgotten_hypotheses(tmp_path, monkeypatch) -> None:
    lake = tmp_path / "lake"
    holdout = tmp_path / "holdout"
    _write_bars(lake)
    _write_holdout(holdout)
    spec = _runner_spec()
    monkeypatch.setattr(LabRunner, "_candidates", lambda *args, **kwargs: [("seed:test", spec)])
    seen: list[int] = []

    def capture(_pipeline, _specs, _train, **kwargs):
        seen.append(kwargs["trials"])
        return ()

    monkeypatch.setattr(runner_module.ValidationPipeline, "run", capture)
    for forgotten in (0, 7000):
        LabRunner(
            lake_root=lake,
            holdout_root=holdout,
            ledger=ExperimentLedger(),
            forgotten_trials=forgotten,
        ).run(instruments=("NSXUSD",), timeframes=(1,), workers=1)

    assert seen == [1, 7001]
    with pytest.raises(ValueError, match="forgotten_trials"):
        LabRunner(lake_root=lake, holdout_root=holdout, forgotten_trials=-1)


def test_lab_manager_pause_nonessential_stops_research_only(tmp_path: Path) -> None:
    manager = LabJobManager(state_root=tmp_path / "lab")
    manager.pause_nonessential()
    assert manager._stop.is_set()
    assert not manager.stop_path.exists()

    # A later manual /lab run clears the disk-pressure stop before starting.
    manager._run = lambda _instruments: None
    assert manager.handle("/lab run gold") == "Strategy Lab run started."
    assert manager._stop.is_set() is False
