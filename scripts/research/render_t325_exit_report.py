"""Render the T-325 markdown report from completed JSON outputs only."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _load(out_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    runs = [
        json.loads((out_dir / Path(item["path"]).name).read_text(encoding="utf-8"))
        for item in summary["runs"]
    ]
    return summary, runs


def _raw(row: dict[str, Any], field: str) -> float:
    return float(row.get(f"{field}_raw", row[field]))


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"trades": 0, "net": 0.0, "gross_profit": 0.0, "gross_loss": 0.0, "pf": None}
    trades = sum(int(row["trades"]) for row in rows)
    gross_profit = sum(_raw(row, "gross_profit") for row in rows)
    gross_loss = sum(_raw(row, "gross_loss") for row in rows)
    net = sum(_raw(row, "net") for row in rows)
    loss = abs(gross_loss)
    return {
        "trades": trades,
        "net": net,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "pf": gross_profit / loss if loss else None,
    }


def _fmt(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    text = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    text.extend("| " + " | ".join(_fmt(value) for value in row) + " |" for row in rows)
    return "\n".join(text)


def _winner_rows(run: dict[str, Any], cost_run: dict[str, Any]) -> list[dict[str, Any]]:
    selection = cost_run["selection"]["rows"]
    holdout = cost_run["holdout"]["rows"]
    keys = [tuple(key) for key in cost_run["eligible_keys"]]
    winners = []
    for concept, direction, session in keys:
        train_rows = [
            row
            for row in selection
            if (row["concept"], row["direction"], row["session"]) == (concept, direction, session)
        ]
        exits = sorted({row["exit_rule"] for row in train_rows})
        totals = {
            exit_rule: _aggregate([row for row in train_rows if row["exit_rule"] == exit_rule])
            for exit_rule in exits
        }
        best_exit = max(
            exits, key=lambda exit_rule: (totals[exit_rule]["net"], totals[exit_rule]["pf"] or -1)
        )
        holdout_rows = [
            row
            for row in holdout
            if (row["concept"], row["direction"], row["session"], row["exit_rule"])
            == (concept, direction, session, best_exit)
        ]
        winners.append(
            {
                "instrument": run["instrument"],
                "timeframe": run["timeframe"],
                "concept": concept,
                "direction": direction,
                "session": session,
                "exit": best_exit,
                "selection": totals[best_exit],
                "holdout": _aggregate(holdout_rows),
            }
        )
    return winners


def render(out_dir: Path, output: Path) -> None:
    summary, runs = _load(out_dir)
    lines = [
        "# T-325 exit study (review-cycle 2 rerun)",
        "",
        f"Source commit: `{summary['source_commit']}`.",
        f"Study command: `{summary.get('command', 'not recorded')}`.",
        f"Report command: `python scripts/research/render_t325_exit_report.py --out-dir {out_dir} "
        f"--output {output}`.",
        "",
        "This report is generated entirely from the completed JSON outputs; no rows are recomputed "
        "while rendering.",
        "The study is read-only research on preserved T-323 rows. No config, gate, risk, spend, "
        "pause/kill, broker, demo/live or deployment setting changed.",
        "",
        "Rules: S1 and S2 are flip-or-stop (stop is checked first on the same bar; S1 is armed "
        "at entry and S2 from the next bar); flip is reported separately. Time exits have no "
        "stop-loss and close at entry_index + ceil(minutes/timeframe) - 1. Excursions use the "
        "same inclusive window.",
        "Eligibility is selected once from the lower-cost run and held fixed for the higher-cost "
        "run. Rows are never combined across concepts, directions or sessions. The winner is "
        "selected on the 2020–2023 total and the same exit is shown on the 2024–2025 holdout.",
        "",
    ]
    winners: list[dict[str, Any]] = []
    for run in runs:
        lines.extend([f"## {run['instrument']} {run['timeframe']}m", ""])
        for cost_run in run["cost_runs"]:
            cost = cost_run["cost_points"]
            lines.extend([f"### Cost {cost} (eligible keys: {len(cost_run['eligible_keys'])})", ""])
            for window_name, _years, window in (
                ("selection 2020–2023", (2020, 2023), cost_run["selection"]),
                ("holdout 2024–2025", (2024, 2025), cost_run["holdout"]),
            ):
                lines.extend([f"#### {window_name}", ""])
                rows = [
                    [
                        row["concept"],
                        row["direction"],
                        row["session"],
                        row["exit_rule"],
                        row["year"],
                        row["trades"],
                        _raw(row, "net"),
                        row["profit_factor"],
                    ]
                    for row in window["rows"]
                ]
                lines.extend(
                    [
                        _table(
                            ["concept", "dir", "session", "exit", "year", "trades", "net", "PF"],
                            rows,
                        ),
                        "",
                    ]
                )
            wins = _winner_rows(run, cost_run)
            winners.extend([{**winner, "cost": cost} for winner in wins])
            lines.extend(["#### Per-row totals and fixed holdout exit", ""])
            total_rows = []
            for winner in wins:
                train = winner["selection"]
                test = winner["holdout"]
                total_rows.append(
                    [
                        winner["concept"],
                        winner["direction"],
                        winner["session"],
                        winner["exit"],
                        train["trades"],
                        train["net"],
                        train["pf"],
                        test["trades"],
                        test["net"],
                        test["pf"],
                    ]
                )
            lines.extend(
                [
                    _table(
                        [
                            "concept",
                            "dir",
                            "session",
                            "winner",
                            "train trades",
                            "train net",
                            "train PF",
                            "holdout trades",
                            "holdout net",
                            "holdout PF",
                        ],
                        total_rows,
                    ),
                    "",
                ]
            )
            excursions = cost_run["selection"]["excursions"]
            if excursions:
                lines.extend(["#### Per-row MFE/MAE (selection window)", ""])
                excursion_rows = [
                    [
                        row["concept"],
                        row["direction"],
                        row["session"],
                        row["year"],
                        row["horizon_minutes"],
                        row["trades"],
                        row["mfe_mean_atr"],
                        row["mfe_median_atr"],
                        row["mfe_p90_atr"],
                        row["mae_mean_atr"],
                        row["mae_median_atr"],
                        row["mae_p90_atr"],
                    ]
                    for row in excursions
                ]
                lines.extend(
                    [
                        _table(
                            [
                                "concept",
                                "dir",
                                "session",
                                "year",
                                "minutes",
                                "trades",
                                "MFE mean",
                                "MFE median",
                                "MFE p90",
                                "MAE mean",
                                "MAE median",
                                "MAE p90",
                            ],
                            excursion_rows,
                        ),
                        "",
                    ]
                )
    positive_train = sum(w["selection"]["net"] > 0 for w in winners)
    positive_holdout = sum(w["holdout"]["net"] > 0 for w in winners)
    lines.extend(
        [
            "## Interpretation",
            "",
            f"Across the {len(winners)} instrument/timeframe/cost/row comparisons, "
            f"{positive_train} selection winners are positive over the full 2020–2023 window "
            f"and {positive_holdout} remain positive on the same-exit 2024–2025 holdout.",
            "These are exploratory historical comparisons, not a claim of robustness or a "
            "production recommendation. Time exits have no stop-loss; a time winner does not "
            "prove downside protection. No exit is enabled by this research.",
            "",
        ]
    )
    output.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    render(args.out_dir, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
