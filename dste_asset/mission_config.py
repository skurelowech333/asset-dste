"""Generic mission-specification loading and validation.

The ASSET bridge intentionally keeps the mission schema independent from any
one trajectory source. Model-specific adapters can consume the validated
``model`` and ``phases`` sections without changing the file handoff layer.
"""

from __future__ import annotations

import json
from pathlib import Path
from .model_adapters import MODEL_ADAPTERS, get_model_adapter

try:
    import yaml
except ImportError:  # YAML support remains optional for JSON-only installs.
    yaml = None

SUPPORTED_MODELS = set(MODEL_ADAPTERS)
SUPPORTED_TARGETS = {
    "none", "dste-terminal", "lunar-circular-orbit", "user-state",
    "circular-orbit"
}


def load_mission(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() in {".yaml", ".yml"}:
            if yaml is None:
                raise ValueError(
                    "YAML missions require PyYAML; install it with `pip install pyyaml`"
                )
            mission = yaml.safe_load(text)
        else:
            mission = json.loads(text)
    except (OSError, json.JSONDecodeError, ValueError, yaml.YAMLError if yaml else ValueError) as exc:
        raise ValueError(f"Could not read mission specification: {path}") from exc
    validate_mission(mission)
    mission["_source"] = str(path)
    return mission


def write_mission(path: Path, mission: dict) -> None:
    """Write JSON or human-editable YAML based on the file extension."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() in {".yaml", ".yml"}:
        if yaml is None:
            raise ValueError(
                "YAML missions require PyYAML; install it with `pip install pyyaml`"
            )
        path.write_text(
            yaml.safe_dump(mission, sort_keys=False, default_flow_style=False),
            encoding="utf-8",
        )
    else:
        path.write_text(json.dumps(mission, indent=2) + "\n", encoding="utf-8")


def resolve_seed_path(mission_path: Path, mission: dict) -> Path:
    seed = mission.get("seed", {})
    value = seed.get("path") if isinstance(seed, dict) else None
    if not value:
        raise ValueError("Mission requires seed.path for the mission-centered solve command")
    path = Path(value)
    return (path if path.is_absolute() else mission_path.parent / path).resolve()


def validate_mission(mission: dict) -> None:
    if not isinstance(mission, dict):
        raise ValueError("Mission specification must be a JSON object")
    model = mission.get("model", {})
    model_type = model.get("type")
    adapter = get_model_adapter(model_type)
    if model_type in {"eppr", "nbody"}:
        options = model.get("options", {})
        adapter.validate_options(options)
        if float(options["epoch_jdf"]) <= float(options["epoch_jd0"]):
            raise ValueError("model.options.epoch_jdf must exceed epoch_jd0")
        if int(options.get("ephemeris_samples", 3000)) < 2:
            raise ValueError("model.options.ephemeris_samples must be at least 2")
    phases = mission.get("phases")
    if not isinstance(phases, list) or not phases:
        raise ValueError("Mission specification requires a non-empty phases list")
    for phase in phases:
        if not isinstance(phase, dict) or not phase.get("name"):
            raise ValueError("Each phase must be an object with a name")
        if phase.get("segments", 2) < 2:
            raise ValueError("Each phase must contain at least two segments")
    target = mission.get("target", {})
    target_type = target.get("type", "none") if isinstance(target, dict) else None
    if target_type not in SUPPORTED_TARGETS:
        raise ValueError(
            f"Unsupported target {target_type!r}; supported targets: "
            f"{', '.join(sorted(SUPPORTED_TARGETS))}"
        )
    if target_type == "user-state":
        state = target.get("options", {}).get("state")
        if not isinstance(state, list) or len(state) != 6:
            raise ValueError("user-state target requires options.state with six values")
    if target_type == "circular-orbit":
        radius = target.get("options", {}).get("radius_nd")
        if not isinstance(radius, (int, float)) or radius <= 0:
            raise ValueError("circular-orbit target requires positive options.radius_nd")
    controls = mission.get("constraints", {}).get("control_bounds", {})
    if controls and not isinstance(controls, dict):
        raise ValueError("constraints.control_bounds must be an object")
    path_constraints = mission.get("constraints", {}).get("path", [])
    if not isinstance(path_constraints, list):
        raise ValueError("constraints.path must be a list")
    for constraint in path_constraints:
        if not isinstance(constraint, dict) or constraint.get("type") not in {
            "state_box", "control_box"
        }:
            raise ValueError(
                "path constraints must use type state_box or control_box"
            )
        if not isinstance(constraint.get("indices"), list):
            raise ValueError("path constraints require an indices list")
        if len(constraint.get("lower", [])) != len(constraint["indices"]):
            raise ValueError("path constraint lower bound length must match indices")
        if len(constraint.get("upper", [])) != len(constraint["indices"]):
            raise ValueError("path constraint upper bound length must match indices")
    for phase in phases:
        for boundary_name in ("initial_state", "final_state"):
            boundary = phase.get(boundary_name)
            if boundary is not None and (
                not isinstance(boundary, list) or len(boundary) != 6
            ):
                raise ValueError(f"{boundary_name} must contain six state values")
    dynamics = mission.get("continuation", {}).get("dynamics", {})
    if dynamics:
        if dynamics.get("parameter") != "perturbation_scale":
            raise ValueError(
                "continuation.dynamics.parameter must be perturbation_scale"
            )
        values = dynamics.get("values")
        if not isinstance(values, list) or len(values) < 2:
            raise ValueError(
                "continuation.dynamics.values requires at least two values"
            )
        values = [float(value) for value in values]
        if (
            values[0] != 0.0
            or values[-1] != 1.0
            or any(value < 0.0 or value > 1.0 for value in values)
            or any(left >= right for left, right in zip(values, values[1:]))
        ):
            raise ValueError(
                "dynamics continuation values must increase from 0.0 to 1.0"
            )
        if dynamics.get("on_failure", "stop") not in {
            "stop", "raise", "retry_with_smaller_step"
        }:
            raise ValueError(
                "continuation.dynamics.on_failure must be stop, raise, "
                "or retry_with_smaller_step"
            )
        if float(dynamics.get("min_step", 1.0e-3)) <= 0.0:
            raise ValueError("continuation.dynamics.min_step must be positive")
        if int(dynamics.get("max_retries", 8)) < 1:
            raise ValueError("continuation.dynamics.max_retries must be >= 1")


def apply_cli_defaults(args, mission: dict):
    """Apply mission settings to the current CR3BP adapter.

    This compatibility layer lets existing CLI commands consume a mission
    file while the solver adapters are incrementally generalized.
    """
    target = mission.get("target", {})
    if isinstance(target, dict) and "type" in target:
        args.target = target["type"]
    phase = mission["phases"][0]
    args.segments = int(phase.get("segments", args.segments))
    if "transcription" in phase:
        args.transcription = phase["transcription"]
    if "control_mode" in phase:
        args.control_mode = phase["control_mode"]
    if "adaptive_mesh" in phase:
        args.adaptive_mesh = bool(phase["adaptive_mesh"])
    time_config = phase.get("time", {})
    if time_config.get("free_final"):
        args.free_final_time = True
    args.stages = int(mission.get("continuation", {}).get("stages", args.stages))
    dynamics = mission.get("continuation", {}).get("dynamics", {})
    if dynamics:
        args.dynamics_scales = [
            float(value) for value in dynamics["values"]
        ]
    constraints = mission.get("constraints", {})
    position_bound = constraints.get("position_bound_nd")
    if position_bound is not None:
        args.max_position_nd = float(position_bound)
        args.max_position_nd_max = float(position_bound)
    controls = constraints.get("control_bounds", {})
    acceleration = controls.get("component_max_m_s2")
    if acceleration is not None:
        args.max_accel_m_s2 = float(acceleration)
    target_options = target.get("options", {}) if isinstance(target, dict) else {}
    if "orbit_altitude_km" in target_options:
        args.orbit_altitude_km = float(target_options["orbit_altitude_km"])
    for term in mission.get("objective", {}).get("terms", []):
        if term.get("type") == "control_effort":
            args.control_effort_weight = float(term.get("weight", 1.0))
        if term.get("type") in {"seed_deviation", "seed_tracking"}:
            args.seed_tracking_weight = float(term.get("weight", 0.0))
        if term.get("type") in {"time", "time_of_flight"}:
            args.time_objective_weight = float(term.get("weight", 0.0))
        if term.get("type") in {"fuel", "control_norm"}:
            args.fuel_objective_weight = float(term.get("weight", 0.0))
    return args
