#!/usr/bin/env python3
"""Sweep DSTE-terminal seed tracking and position-bound tradeoffs."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


def parse_values(value):
    return [float(item) for item in value.split(",") if item.strip()]


def run_sweep(args):
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    cli = Path(__file__).resolve().parents[1] / "dste_asset_cli.py"
    for weight in args.weights:
        for bound in args.bounds:
            case = f"w{weight:g}_b{bound:g}".replace(".", "p")
            output = args.output / case / "solution.csv"
            command = [
                sys.executable, str(cli), "refine", str(args.dste),
                "--target", "dste-terminal",
                "--seed-tracking-weight", str(weight),
                "--max-position-nd", str(bound),
                "--max-position-nd-max", str(bound),
                "--segments", str(args.segments),
                "--transcription", args.transcription,
                "--control-mode", "HighestOrderSpline",
                "--output", str(output),
            ]
            print(f"Running {case}...", flush=True)
            completed = subprocess.run(
                command, cwd=cli.parent, capture_output=True,
                text=True, check=False,
            )
            report_path = output.with_suffix(".report.json")
            record = {
                "case": case,
                "seed_tracking_weight": weight,
                "position_bound_nd": bound,
                "return_code": completed.returncode,
                "report": str(report_path),
            }
            if report_path.is_file():
                report = json.loads(report_path.read_text(encoding="utf-8"))
                for key in (
                    "status", "result_classification", "solver_converged",
                    "terminal_target_residual_nd",
                    "max_terminal_state_delta_from_DSTE_seed_nd",
                    "max_state_delta_from_DSTE_seed_nd",
                    "max_abs_position_nd", "position_bound_active",
                    "max_control_component_m_s2",
                ):
                    record[key] = report.get(key)
            else:
                record["status"] = "failed_without_report"
                record["stderr"] = completed.stderr[-1000:]
            records.append(record)

    summary = args.output / "sweep_summary.json"
    summary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    csv_path = args.output / "sweep_summary.csv"
    fields = sorted({key for record in records for key in record})
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(f"Wrote {summary}")
    print(f"Wrote {csv_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("runs/dste_terminal/sweep"))
    parser.add_argument("--weights", type=parse_values,
                        default=parse_values("0,0.01,0.1,1,10"))
    parser.add_argument("--bounds", type=parse_values,
                        default=parse_values("0.5,0.75,1,1.5,2"))
    parser.add_argument("--segments", type=int, default=100)
    parser.add_argument("--transcription", default="LGL7")
    args = parser.parse_args()
    if any(value < 0 for value in args.weights):
        parser.error("seed tracking weights must be non-negative")
    if any(value <= 0 for value in args.bounds):
        parser.error("position bounds must be positive")
    run_sweep(args)


if __name__ == "__main__":
    main()
