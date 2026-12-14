"""Single-file mission runner for command line users and Spyder.

Quick start:

    python run_mission.py

For Spyder, edit MISSION_FILE and OUTPUT_DIRECTORY below, then press Run.
Command-line arguments override those defaults.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import sys
from pathlib import Path as _P

sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from mission_runner import run_mission as execute_mission


def run(mission_file, output_directory, dry_run=False):
    """Run the configured mission and return its report as a dictionary."""
    return execute_mission(
        mission_file,
        output_dir=output_directory,
        dry_run=dry_run,
    )


def main(default_mission, default_output):
    parser = argparse.ArgumentParser(
        description="Run one mission from the command line or Spyder."
    )
    parser.add_argument(
        "--mission", type=Path, default=default_mission,
        help=f"mission JSON (default: {default_mission})",
    )
    parser.add_argument(
        "--output", type=Path, default=default_output,
        help=f"run directory (default: {default_output})",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="validate and summarize the mission without invoking ASSET",
    )
    args = parser.parse_args()
    report = run(args.mission, args.output, args.dry_run)
    print("\nReturned report:")
    print(report)
    return report


# Spyder leaves this variable available in the workspace after execution.
report = None

if __name__ == "__main__":
    # Edit the paths in this block when running directly from Spyder.
    PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
    MISSION_FILE = PROJECT_DIRECTORY / "examples" / "mission_cr3bp_continuation.yaml"
    OUTPUT_DIRECTORY = PROJECT_DIRECTORY / "runs" / "latest"
    report = main(MISSION_FILE, OUTPUT_DIRECTORY)
