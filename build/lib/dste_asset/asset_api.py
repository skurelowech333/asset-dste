"""High-level Python API for building and running DSTE-ASSET missions.

The API intentionally produces the same mission schema used by the CLI. Users
can start with a small Python object and still export the generated YAML or a
conventional runnable Python script for advanced work.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .mission_config import load_mission, validate_mission, write_mission
from .mission_runner import run_mission


class Mission:
    """Fluent mission builder backed by the repository mission schema."""

    def __init__(self, specification: dict[str, Any] | None = None):
        self.specification = specification or {
            "schema": "dste-asset-mission-v1",
            "model": {"type": "earth_moon_cr3bp"},
            "phases": [{"name": "main", "segments": 100}],
            "target": {"type": "none"},
            "constraints": {},
            "objective": {"terms": []},
        }
        self._path: Path | None = None

    @classmethod
    def from_file(cls, path: str | Path) -> "Mission":
        path = Path(path).resolve()
        mission = cls(load_mission(path))
        mission._path = path
        return mission

    @classmethod
    def create(
        cls,
        *,
        model: str = "earth_moon_cr3bp",
        seed: str | Path | None = None,
        frame: str | None = None,
        segments: int = 100,
        transcription: str = "LGL7",
    ) -> "Mission":
        mission = cls()
        mission.specification["model"] = {"type": model}
        if frame:
            mission.set_frame(frame)
        mission.specification["phases"] = [{
            "name": "main",
            "segments": segments,
            "transcription": transcription,
            "control_mode": "HighestOrderSpline",
        }]
        if seed is not None:
            mission.use_seed(seed)
        return mission

    def use_seed(
        self,
        path: str | Path,
        format: str = "dste",
        *,
        frame: str | None = None,
    ) -> "Mission":
        self.specification["seed"] = {
            "path": str(Path(path)),
            "format": format,
        }
        if frame:
            self.specification["model"]["seed_frame"] = frame
        return self

    def set_frame(self, frame: str) -> "Mission":
        """Select the native coordinate frame used by the model adapter."""
        if not frame or not isinstance(frame, str):
            raise ValueError("frame must be a non-empty string")
        self.specification.setdefault("model", {})["frame"] = frame
        return self

    def set_model_options(self, **options: Any) -> "Mission":
        self.specification.setdefault("model", {}).setdefault("options", {}).update(options)
        return self

    def set_target_state(self, state: Iterable[float]) -> "Mission":
        state = [float(value) for value in state]
        if len(state) != 6:
            raise ValueError("terminal state must contain six values")
        self.specification["target"] = {
            "type": "user-state",
            "options": {"state": state},
        }
        return self

    def match_seed_terminal(self) -> "Mission":
        self.specification["target"] = {"type": "dste-terminal"}
        return self

    def set_position_bound(self, bound_nd: float) -> "Mission":
        if bound_nd <= 0:
            raise ValueError("position bound must be positive")
        self.specification.setdefault("constraints", {})["position_bound_nd"] = float(bound_nd)
        return self

    def set_control_limit(self, acceleration_m_s2: float) -> "Mission":
        if acceleration_m_s2 <= 0:
            raise ValueError("control limit must be positive")
        self.specification.setdefault("constraints", {}).setdefault(
            "control_bounds", {}
        )["component_max_m_s2"] = float(acceleration_m_s2)
        return self

    def add_objective(self, name: str, weight: float = 1.0) -> "Mission":
        if weight < 0:
            raise ValueError("objective weight must be non-negative")
        aliases = {
            "control": "control_effort",
            "control_effort": "control_effort",
            "seed": "seed_deviation",
            "seed_tracking": "seed_deviation",
            "time": "time_of_flight",
            "fuel": "fuel",
        }
        objective_type = aliases.get(name, name)
        self.specification.setdefault("objective", {}).setdefault("terms", []).append({
            "type": objective_type,
            "weight": float(weight),
        })
        return self

    def set_dynamics_continuation(
        self,
        values: Iterable[float] = (0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0),
        *,
        on_failure: str = "stop",
        min_step: float = 1.0e-3,
        max_retries: int = 8,
    ) -> "Mission":
        self.specification["continuation"] = {
            "dynamics": {
                "parameter": "perturbation_scale",
                "values": [float(value) for value in values],
                "on_failure": on_failure,
                "min_step": float(min_step),
                "max_retries": int(max_retries),
            }
        }
        return self

    def set_phase(self, name: str = "main", **settings: Any) -> "Mission":
        phases = self.specification.setdefault("phases", [])
        phase = next((item for item in phases if item.get("name") == name), None)
        if phase is None:
            phase = {"name": name}
            phases.append(phase)
        phase.update(settings)
        return self

    def validate(self) -> "Mission":
        validate_mission(self.specification)
        return self

    def save(self, path: str | Path) -> Path:
        path = Path(path).resolve()
        self.validate()
        write_mission(path, self.specification)
        self._path = path
        return path

    def dry_run(self) -> dict[str, Any]:
        self.validate()
        if self._path is None:
            raise ValueError("save the mission before calling dry_run()")
        return run_mission(self._path, dry_run=True)

    def solve(
        self,
        output_dir: str | Path | None = None,
        *,
        auto_plot: bool = True,
        auto_export: bool = True,
        smooth_samples: int = 2000,
    ) -> dict[str, Any]:
        self.validate()
        if self._path is None:
            raise ValueError("save the mission before calling solve()")
        return run_mission(
            self._path,
            output_dir=output_dir,
            auto_plot=auto_plot,
            auto_export=auto_export,
            smooth_samples=smooth_samples,
        )

    def export_script(self, path: str | Path) -> Path:
        """Write a conventional Python entry point that runs this mission."""
        if self._path is None:
            raise ValueError("save the mission before exporting a script")
        path = Path(path).resolve()
        mission_path = self._path
        path.write_text(
            "from pathlib import Path\n"
            "from mission_runner import run_mission\n\n"
            f"MISSION = Path({str(mission_path)!r})\n"
            f"report = run_mission(MISSION, output_dir=Path({str(path.parent / 'run')!r}))\n"
            "print(report)\n",
            encoding="utf-8",
        )
        return path

    def to_dict(self) -> dict[str, Any]:
        return json.loads(json.dumps(self.specification))
