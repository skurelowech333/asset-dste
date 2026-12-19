"""Library-level mission solver facade.

The CLI remains the compatibility entry point while solver internals are
incrementally moved behind this API.
"""

from __future__ import annotations

import json
from pathlib import Path

from dste_asset_cli import main
from .mission_config import load_mission, resolve_seed_path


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
        arguments = ["solve", str(self.mission_path)]
        if dry_run:
            arguments.append("--dry-run")
        elif output_dir is not None:
            arguments.extend(["--output", str(Path(output_dir).resolve())])
        exit_code = main(arguments)
        if exit_code not in (0, None):
            raise RuntimeError(f"Mission solve failed with exit code {exit_code}")
        if dry_run:
            return {
                "mission": str(self.mission_path),
                "seed": str(resolve_seed_path(self.mission_path, self.specification)),
                "model": self.specification["model"]["type"],
                "dry_run": True,
            }
        run_dir = (
            Path(output_dir).resolve()
            if output_dir is not None
            else self.mission_path.parent / f"{self.mission_path.stem}_run"
        )
        report_path = run_dir / "solution.report.json"
        return json.loads(report_path.read_text(encoding="utf-8"))
