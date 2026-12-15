"""Library-level mission solver facade.

The CLI remains the compatibility entry point while solver internals are
incrementally moved behind this API.
"""

from __future__ import annotations

from pathlib import Path

from mission_config import load_mission
from mission_runner import run_mission


class MissionSolver:
    """Run a validated mission without constructing CLI argument lists."""

    def __init__(self, mission_path: Path):
        self.mission_path = Path(mission_path).resolve()
        self.specification = load_mission(self.mission_path)

    @classmethod
    def from_file(cls, mission_path):
        return cls(Path(mission_path))

    def validate(self):
        return self.specification

    def solve(self, output_dir, *, dry_run=False):
        return run_mission(
            self.mission_path,
            output_dir=None if dry_run else Path(output_dir).resolve(),
            dry_run=dry_run,
        )
