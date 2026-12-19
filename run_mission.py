"""Single-file mission runner for the command line and Spyder.

Command line:

    python run_mission.py [--mission FILE] [--output DIR] [--dry-run]

Spyder: edit the settings below and press Run (F5). The result is left in
the ``report`` variable. Command-line arguments override these settings.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dste_asset.mission_runner import run_mission as execute_mission

# ---- Settings (edit these when running from Spyder) ----------------------
PROJECT_DIRECTORY = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
MISSION_FILE = PROJECT_DIRECTORY / "examples" / "mission_cr3bp_continuation.yaml"
OUTPUT_DIRECTORY = PROJECT_DIRECTORY / "runs" / "latest"
DRY_RUN = False  # True validates and summarizes without invoking ASSET
# --------------------------------------------------------------------------


def run(mission_file=MISSION_FILE, output_directory=OUTPUT_DIRECTORY, dry_run=DRY_RUN):
    """Run a mission and return its report as a dictionary."""
    return execute_mission(
        mission_file,
        output_dir=output_directory,
        dry_run=dry_run,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one mission from the command line or Spyder."
    )
    parser.add_argument(
        "--mission", type=Path, default=MISSION_FILE,
        help=f"mission JSON/YAML (default: {MISSION_FILE})",
    )
    parser.add_argument(
        "--output", type=Path, default=OUTPUT_DIRECTORY,
        help=f"run directory (default: {OUTPUT_DIRECTORY})",
    )
    parser.add_argument(
        "--dry-run", action="store_true", default=DRY_RUN,
        help="validate and summarize the mission without invoking ASSET",
    )
    # Ignore extra arguments injected by IDE consoles such as Spyder.
    args, _ = parser.parse_known_args(argv)
    result = run(args.mission, args.output, args.dry_run)
    print("\nMission report available in the variable: report")
    print(result)
    return result


# Spyder leaves this variable in the workspace after execution.
report = None

if __name__ == "__main__":
    report = main()
