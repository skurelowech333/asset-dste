"""Small Python API for running missions from Spyder or other IDEs.

The command-line interface remains the canonical implementation.  These
helpers provide an IDE-friendly wrapper without requiring subprocess calls.
"""

from __future__ import annotations

import json
from pathlib import Path

from dste_asset_cli import main, read_seed, write_csv
from mission_config import load_mission, resolve_seed_path
from mission_solver import MissionSolver


def run_mission(
    mission_path,
    *,
    output_dir=None,
    dry_run=False,
    auto_plot=True,
    auto_export=True,
    smooth_samples=2000,
):
    """Run a mission and return its report, or a dry-run summary.

    Parameters may be strings or :class:`pathlib.Path` objects.  The function
    prints the same diagnostics as the CLI and returns a Python dictionary so
    Spyder users can inspect results interactively.
    """
    mission_path = Path(mission_path).resolve()
    mission = load_mission(mission_path)
    seed_path = resolve_seed_path(mission_path, mission)
    if not seed_path.is_file():
        raise FileNotFoundError(f"Mission seed does not exist: {seed_path}")

    solver = MissionSolver.from_file(mission_path)
    arguments = ["solve", str(mission_path)]
    if dry_run:
        arguments.append("--dry-run")
    elif output_dir is not None:
        arguments.extend(["--output", str(Path(output_dir).resolve())])

    exit_code = main(arguments)
    if exit_code not in (0, None):
        raise RuntimeError(f"Mission command failed with exit code {exit_code}")
    if dry_run:
        return {
            "mission": str(mission_path),
            "seed": str(seed_path),
            "model": mission["model"]["type"],
            "phases": [phase["name"] for phase in mission["phases"]],
            "target": mission.get("target", {}).get("type", "none"),
            "dry_run": True,
        }

    run_dir = (
        Path(output_dir).resolve()
        if output_dir is not None
        else mission_path.parent / f"{mission_path.stem}_run"
    )
    run_dir.mkdir(parents=True, exist_ok=True)
    _, seed_rows = read_seed(seed_path, mission)
    seed_csv = run_dir / "seed.csv"
    write_csv(seed_csv, seed_rows)
    report_path = run_dir / "solution.report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    artifacts = {"seed_csv": str(seed_csv)}
    if auto_plot and mission.get("seed", {}).get("format", "dste") in {
        "dste", "yaml", "yml"
    }:
        plot_dir = run_dir / "plots"
        main(["plot", str(seed_path), str(run_dir / "solution.csv"),
              "--mission", str(mission_path),
              "--output-dir", str(plot_dir),
              "--smooth-samples", str(smooth_samples),
              "--smooth-csv", str(run_dir / "solution_dense.csv")])
        artifacts["plot_directory"] = str(plot_dir)
        artifacts["dense_csv"] = str(run_dir / "solution_dense.csv")
    if auto_export and mission.get("seed", {}).get("format", "dste") == "dste":
        export_path = run_dir / "asset_solution.dste.txt"
        main(["export-dste", str(run_dir / "solution.csv"),
              "--template", str(seed_path), "--output", str(export_path)])
        artifacts["dste_export"] = str(export_path)
    report["pipeline_artifacts"] = artifacts
    return report


def validate_mission(mission_path):
    """Validate a mission file and return its parsed specification."""
    return load_mission(Path(mission_path).resolve())
