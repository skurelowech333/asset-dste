"""Editable Spyder entry point for a mission run.

Open this file in Spyder, edit MISSION_PATH and OUTPUT_DIR, then run the
file.  The resulting report is left in the ``report`` variable.
"""

from pathlib import Path

from mission_runner import run_mission


PROJECT_ROOT = Path(__file__).resolve().parent
MISSION_PATH = PROJECT_ROOT / "examples" / "mission_cr3bp_continuation.yaml"
OUTPUT_DIR = PROJECT_ROOT / "runs" / "spyder_cr3bp"

# Set to True to inspect the resolved formulation without running ASSET.
DRY_RUN = False

report = run_mission(
    MISSION_PATH,
    output_dir=OUTPUT_DIR,
    dry_run=DRY_RUN,
)

print("\nMission report available in the Spyder variable: report")
print(report)
