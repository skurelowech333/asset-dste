"""Versioned DSTE-ASSET trajectory interchange contract.

The interchange format deliberately keeps samples as plain JSON values so it
can be produced by DSTE and consumed by Python, Java, or C++ without relying
on a Python-specific serialization format.
"""

from __future__ import annotations

import math
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Any

SCHEMA = "dste-asset-trajectory-v1"
STATE_ORDER = ("x", "y", "z", "vx", "vy", "vz")
CONTROL_ORDER = ("ux", "uy", "uz")
CONTINUITY_VALUES = {"continuous", "jump_allowed", "not_applicable"}
SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / (
    "dste-asset-trajectory-v1.schema.json"
)


class FormalSchemaError(ValueError):
    """Raised when a document fails the language-neutral JSON Schema."""


class SemanticSchemaError(ValueError):
    """Raised when a structurally valid document fails Python semantics."""


class CompatibilityError(ValueError):
    """Raised when trajectory metadata cannot be used by the mission model."""


@dataclass(frozen=True)
class NormalizedTrajectory:
    """Validated source-neutral trajectory passed between bridge layers."""

    document: dict
    metadata: dict
    segments: tuple[dict, ...]
    rows: tuple[tuple[float, ...], ...]

    @classmethod
    def from_document(cls, document: dict) -> "NormalizedTrajectory":
        normalized = validate_trajectory(document)
        metadata, rows = to_rows(normalized)
        return cls(
            document=normalized,
            metadata=metadata,
            segments=tuple(normalized["segments"]),
            rows=tuple(tuple(row) for row in rows),
        )


@dataclass(frozen=True)
class TrajectoryModelContext:
    """Model metadata resolved from a versioned trajectory document."""

    schema: str
    model_type: str
    frame: str
    epoch: dict | None
    units: dict | None
    normalization: dict | None
    bodies: dict | None
    dynamics: dict | None
    source: dict

    @classmethod
    def from_document(cls, document: dict) -> "TrajectoryModelContext":
        model = document["model"]
        return cls(
            schema=document["schema"],
            model_type=model["type"],
            frame=model["frame"],
            epoch=model.get("epoch"),
            units=model.get("units"),
            normalization=model.get("normalization"),
            bodies=model.get("bodies"),
            dynamics=model.get("dynamics"),
            source=document.get("source", document.get("metadata", {})),
        )

    def as_dict(self) -> dict:
        return {
            "schema": self.schema,
            "model_type": self.model_type,
            "frame": self.frame,
            "epoch": self.epoch,
            "units": self.units,
            "normalization": self.normalization,
            "bodies": self.bodies,
            "dynamics": self.dynamics,
            "source": self.source,
        }


def resolve_model_context(
    context: TrajectoryModelContext,
    mission_model: dict,
) -> dict:
    """Validate and return the resolved trajectory/mission model context."""
    document = {
        "schema": context.schema,
        "model": {
            "type": context.model_type,
            "frame": context.frame,
            "epoch": context.epoch,
            "units": context.units,
            "normalization": context.normalization,
            "bodies": context.bodies,
            "dynamics": context.dynamics,
        },
        "segments": [{"id": "context", "samples": [
            {"t": 0.0, "state": [0.0] * 6},
            {"t": 1.0, "state": [0.0] * 6},
        ]}],
    }
    validate_model_compatibility(document, mission_model)
    conflicts = []
    if mission_model.get("type") == "two_body":
        options = mission_model.get("options", {})
        body = (context.bodies or {}).get("primary", {})
        normalization = context.normalization or {}
        if "mu_km3_s2" in body and "mu_km3_s2" in options:
            if not math.isclose(float(body["mu_km3_s2"]),
                                float(options["mu_km3_s2"])):
                conflicts.append("primary body mu_km3_s2")
        if "lstar" in normalization and "lstar_km" in options:
            if not math.isclose(float(normalization["lstar"]),
                                float(options["lstar_km"])):
                conflicts.append("normalization.lstar")
    if conflicts:
        raise CompatibilityError(
            "Trajectory and mission model conflict in: " + ", ".join(conflicts)
        )
    return {
        "trajectory": context.as_dict(),
        "mission_model": dict(mission_model),
        "resolution": {
            "model": "mission",
            "frame": "trajectory",
            "units": "trajectory",
            "normalization": "trajectory",
            "epoch": "trajectory",
        },
    }


def validate_model_compatibility(document: dict, mission_model: dict) -> None:
    """Reject unit/frame/model combinations the current ASSET adapters cannot use."""
    if not isinstance(mission_model, dict):
        return
    model = document.get("model", {})
    if not isinstance(model, dict):
        return
    mission_type = mission_model.get("type")
    trajectory_type = model.get("type")
    dynamics = model.get("dynamics") or {}
    dynamics_type = dynamics.get("type") if isinstance(dynamics, dict) else None
    if trajectory_type and mission_type and trajectory_type != mission_type:
        if not (
            mission_type == "earth_moon_cr3bp"
            and dynamics_type == "cr3bp"
        ):
            raise CompatibilityError(
                "Trajectory model.type "
                f"{trajectory_type!r} does not match mission model.type "
                f"{mission_type!r}"
            )

    frame = str(model.get("frame", "")).strip().casefold()
    if mission_type == "earth_moon_cr3bp":
        if "cr3bp" not in frame or "rotat" not in frame:
            raise CompatibilityError(
                "earth_moon_cr3bp requires a CR3BP rotating trajectory frame; "
                f"got {model.get('frame')!r}"
            )
    elif mission_type == "two_body":
        expected = str(mission_model.get("frame", "inertial")).casefold()
        if frame != expected:
            raise CompatibilityError(
                f"two_body requires frame {expected!r}; got {model.get('frame')!r}"
            )
    elif mission_type in {"eppr", "nbody"}:
        expected = str(
            mission_model.get("optimization_frame", mission_type)
        ).casefold()
        if expected == "cr3bp":
            compatible = "cr3bp" in frame and "rotat" in frame
        else:
            compatible = expected in frame
        if not compatible:
            raise CompatibilityError(
                f"{mission_type} requires a {expected} trajectory frame; "
                f"got {model.get('frame')!r}"
            )

    units = model.get("units")
    if isinstance(units, dict):
        for name in ("time", "position", "velocity"):
            value = str(units.get(name, "")).strip().casefold()
            if value != "nondimensional":
                raise CompatibilityError(
                    f"ASSET seed {name} units must be 'nondimensional'; "
                    f"got {units.get(name)!r}"
                )
        has_controls = any(
            "control" in sample
            for segment in document.get("segments", [])
            for sample in segment.get("samples", [])
        )
        if has_controls and "control" in units:
            if str(units["control"]).strip().casefold() != "nondimensional":
                raise CompatibilityError(
                    "ASSET seed control units must be 'nondimensional'; "
                    f"got {units['control']!r}"
                )
    normalization = model.get("normalization")
    if isinstance(normalization, dict) and normalization.get("type") != "nondimensional":
        raise CompatibilityError(
            "Current ASSET adapters require nondimensional trajectory normalization"
        )


def validate_formal_schema(document: Any, schema_path: Path | None = None) -> None:
    """Validate a document with the published JSON Schema.

    Structural/type failures are reported separately from the semantic checks
    in :func:`validate_trajectory`. The dependency is optional for library
    consumers that only need the built-in semantic validator.
    """
    try:
        import jsonschema
    except ImportError as exc:
        raise FormalSchemaError(
            "Formal trajectory validation requires jsonschema; "
            "install it with `python -m pip install jsonschema`"
        ) from exc
    schema_file = Path(schema_path) if schema_path else SCHEMA_PATH
    try:
        schema = json.loads(schema_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FormalSchemaError(
            f"Could not read trajectory JSON Schema: {schema_file}"
        ) from exc
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda error: list(error.path))
    if errors:
        details = []
        for error in errors[:10]:
            path = list(error.path)
            if error.validator == "required" and isinstance(error.validator_value, list):
                missing = next(
                    (
                        name for name in error.validator_value
                        if isinstance(error.instance, dict) and name not in error.instance
                    ),
                    None,
                )
                if missing:
                    path.append(missing)
            location = ".".join(str(part) for part in path) or "<document>"
            details.append(f"{location}: {error.message}")
        suffix = f" ({len(errors)} errors total)" if len(errors) > 10 else ""
        raise FormalSchemaError(
            "Trajectory failed formal schema validation" + suffix + ":\n- "
            + "\n- ".join(details)
        )


def validate_document(document: Any, *, formal: bool = False) -> dict:
    """Run formal structural validation optionally followed by semantic checks."""
    if formal:
        validate_formal_schema(document)
    try:
        return validate_trajectory(document)
    except ValueError as exc:
        raise SemanticSchemaError(
            f"Semantic trajectory validation failed: {exc}"
        ) from exc


def validate_file(path: Path, *, formal: bool = True) -> dict:
    """Load and validate a JSON/YAML trajectory document."""
    document = parse_document(path)
    return validate_document(document, formal=formal)

try:
    import yaml
except ImportError:  # YAML remains optional for JSON-only integrations.
    yaml = None


def parse_document(path) -> dict:
    """Parse JSON or safe YAML without applying schema validation."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() in {".yaml", ".yml"}:
            if yaml is None:
                raise ValueError(
                    "YAML trajectories require PyYAML; install it with `pip install pyyaml`"
                )
            document = yaml.safe_load(text)
        else:
            document = json.loads(text)
    except (OSError, ValueError, json.JSONDecodeError,
            yaml.YAMLError if yaml is not None else ValueError) as exc:
        raise ValueError(f"Could not read trajectory document: {path}") from exc
    return document


def load_document(path) -> dict:
    """Load and semantically validate a JSON/YAML trajectory document."""
    return validate_trajectory(parse_document(path))


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field} must be a finite number")
    return result


def _validate_samples(samples: Any, segment_name: str) -> list[list[float]]:
    if not isinstance(samples, list) or len(samples) < 2:
        raise ValueError(f"{segment_name}.samples must contain at least two samples")
    rows = []
    for index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise ValueError(f"{segment_name}.samples[{index}] must be an object")
        time = _number(sample.get("t"), f"{segment_name}.samples[{index}].t")
        state = sample.get("state")
        if not isinstance(state, list) or len(state) != 6:
            raise ValueError(
                f"{segment_name}.samples[{index}].state must contain six values"
            )
        row = [time] + [
            _number(value, f"{segment_name}.samples[{index}].state[{position}]")
            for position, value in enumerate(state)
        ]
        control = sample.get("control")
        if control is not None:
            if not isinstance(control, list) or len(control) != 3:
                raise ValueError(
                    f"{segment_name}.samples[{index}].control must contain three values"
                )
            row.extend([
                _number(value, f"{segment_name}.samples[{index}].control[{position}]")
                for position, value in enumerate(control)
            ])
        rows.append(row)
    if not all(left[0] < right[0] for left, right in zip(rows, rows[1:])):
        raise ValueError(f"{segment_name}.samples time must be strictly increasing")
    return rows


def validate_trajectory(document: Any) -> dict:
    """Validate and return a normalized trajectory interchange document."""
    if not isinstance(document, dict):
        raise ValueError("Trajectory interchange document must be an object")
    if document.get("schema") != SCHEMA:
        raise ValueError(f"Trajectory schema must be {SCHEMA!r}")
    model = document.get("model")
    if not isinstance(model, dict) or not model.get("type"):
        raise ValueError("Trajectory document requires model.type")
    epoch = model.get("epoch")
    if epoch is not None and (
        not isinstance(epoch, dict) or not isinstance(epoch.get("scale"), str)
    ):
        raise ValueError("model.epoch.scale must be provided when epoch is present")
    if epoch and epoch["scale"] != "relative" and not epoch.get("value"):
        raise ValueError(
            "model.epoch.value is required unless model.epoch.scale is relative"
        )
    units = model.get("units")
    if units is not None:
        if not isinstance(units, dict):
            raise ValueError("model.units must be an object when provided")
        for name in ("time", "position", "velocity"):
            if not isinstance(units.get(name), str) or not units[name].strip():
                raise ValueError(f"model.units.{name} is required when units are present")
        if "mass" in units:
            raise ValueError(
                "Mass-bearing trajectories are not supported by the six-state "
                "ASSET CR3BP adapter"
            )
    if not isinstance(model.get("frame"), str) or not model["frame"].strip():
        raise ValueError("Trajectory document requires model.frame")
    normalization = model.get("normalization")
    if normalization is not None and not isinstance(normalization, dict):
        raise ValueError("model.normalization must be an object when provided")
    if normalization and normalization.get("type") == "nondimensional":
        for name in ("lstar", "tstar", "vstar"):
            value = _number(normalization.get(name), f"model.normalization.{name}")
            if value <= 0:
                raise ValueError(f"model.normalization.{name} must be positive")
    elif normalization and normalization.get("type") != "dimensional":
        raise ValueError(
            "model.normalization.type must be dimensional or nondimensional"
        )
    bodies = model.get("bodies")
    if bodies is not None:
        if not isinstance(bodies, dict):
            raise ValueError("model.bodies must be an object when provided")
        for role in ("primary", "secondary"):
            body = bodies.get(role)
            if not isinstance(body, dict):
                raise ValueError(f"model.bodies.{role} must be an object")
            if body.get("name") is not None and not isinstance(body["name"], str):
                raise ValueError(f"model.bodies.{role}.name must be a string when provided")
            if "mu_km3_s2" in body and _number(
                body["mu_km3_s2"], f"model.bodies.{role}.mu_km3_s2"
            ) <= 0:
                raise ValueError(f"model.bodies.{role}.mu_km3_s2 must be positive")
    dynamics = model.get("dynamics")
    if dynamics is not None and (
        not isinstance(dynamics, dict) or dynamics.get("type") not in {
        "cr3bp", "two_body", "eppr", "nbody"
        }
    ):
        raise ValueError(
            "model.dynamics.type must be one of: "
            "cr3bp, two_body, eppr, or nbody"
        )
    segments = document.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("Trajectory document requires a non-empty segments list")
    normalized_segments = []
    for index, segment in enumerate(segments):
        name = f"segments[{index}]"
        if not isinstance(segment, dict):
            raise ValueError(f"{name} must be an object")
        segment_id = segment.get("id", str(index))
        if not isinstance(segment_id, str) or not segment_id.strip():
            raise ValueError(f"{name}.id must be a non-empty string")
        state_order = segment.get("state_order", list(STATE_ORDER))
        if state_order != list(STATE_ORDER):
            raise ValueError(f"{name}.state_order must be {list(STATE_ORDER)!r}")
        control_order = segment.get("control_order")
        if control_order is not None and control_order != list(CONTROL_ORDER):
            raise ValueError(f"{name}.control_order must be {list(CONTROL_ORDER)!r}")
        rows = _validate_samples(segment.get("samples"), name)
        continuity = segment.get("continuity_to_next", {})
        if not isinstance(continuity, dict):
            raise ValueError(f"{name}.continuity_to_next must be an object")
        if continuity.get("mass") == "jump_allowed":
            raise ValueError(
                "Mass continuity is not supported by the six-state ASSET adapter"
            )
        for field in ("time", "position", "velocity", "mass"):
            value = continuity.get(field, "continuous")
            if value not in CONTINUITY_VALUES:
                raise ValueError(
                    f"{name}.continuity_to_next.{field} must be one of "
                    f"{sorted(CONTINUITY_VALUES)}"
                )
        events = segment.get("events", [])
        if not isinstance(events, list):
            raise ValueError(f"{name}.events must be a list")
        normalized_events = []
        for event_index, event in enumerate(events):
            if not isinstance(event, dict) or event.get("type") != "impulsive_delta_v":
                raise ValueError(
                    f"{name}.events[{event_index}] must be an impulsive_delta_v event"
                )
            delta_v = event.get("delta_v")
            if not isinstance(delta_v, list) or len(delta_v) != 3:
                raise ValueError(f"{name}.events[{event_index}].delta_v must have three values")
            normalized_events.append({
                "type": "impulsive_delta_v",
                "delta_v": [_number(v, f"{name}.events[{event_index}].delta_v") for v in delta_v],
                "units": event.get("units", "nondimensional"),
            })
        normalized_segments.append({
            **segment,
            "id": segment_id,
            "state_order": list(STATE_ORDER),
            "continuity_to_next": {
                field: continuity.get(field, "continuous")
                for field in ("time", "position", "velocity", "mass")
            },
            "events": normalized_events,
            "samples": [
                {
                    "t": row[0],
                    "state": row[1:7],
                    **({"control": row[7:10]} if len(row) == 10 else {}),
                }
                for row in rows
            ],
        })
    for left, right in zip(normalized_segments, normalized_segments[1:]):
        events = left.get("events", [])
        if events:
            if left["continuity_to_next"]["velocity"] != "jump_allowed":
                raise ValueError(
                    f"{left['id']} impulsive_delta_v requires velocity jump_allowed"
                )
            before = left["samples"][-1]["state"][3:6]
            after = right["samples"][0]["state"][3:6]
            for event in events:
                expected = [before[i] + event["delta_v"][i] for i in range(3)]
                if any(abs(expected[i] - after[i]) > 1.0e-8 for i in range(3)):
                    raise ValueError(
                        f"{left['id']} impulsive_delta_v does not match boundary velocity"
                    )
    return {**document, "segments": normalized_segments}


def from_rows(
    rows: list[list[float]],
    *,
    model_type: str = "earth_moon_cr3bp",
    frame: str = "CR3BP rotating",
    units: dict[str, str] | None = None,
    segment_id: str = "segment-0",
    metadata: dict | None = None,
) -> dict:
    """Build a v1 document from normalized seven/ten-column rows."""
    if units is None:
        units = {"time": "nondimensional", "position": "nondimensional",
                 "velocity": "nondimensional"}
    samples = []
    for index, row in enumerate(rows):
        if len(row) not in (7, 10):
            raise ValueError(f"rows[{index}] must contain seven or ten values")
        sample = {"t": row[0], "state": row[1:7]}
        if len(row) == 10:
            sample["control"] = row[7:10]
        samples.append(sample)
    return validate_trajectory({
        "schema": SCHEMA,
        "model": {
            "type": model_type,
            "frame": frame,
            "epoch": {"value": None, "scale": "relative"},
            "units": units,
            "normalization": {
                "type": "nondimensional",
                "lstar": 1.0,
                "tstar": 1.0,
                "vstar": 1.0,
            },
            "bodies": {
                "primary": {"name": "Earth", "mu_km3_s2": 398600.4418},
                "secondary": {"name": "Moon", "mu_km3_s2": 4902.801},
            },
            "dynamics": {"type": "cr3bp"},
        },
        "metadata": metadata or {},
        "segments": [{
            "id": segment_id,
            "state_order": list(STATE_ORDER),
            **({"control_order": list(CONTROL_ORDER)} if rows and len(rows[0]) == 10 else {}),
            "samples": samples,
        }],
    })


def from_dste(metadata: dict, rows: list[list[float]],
              body_names: dict[str, str] | None = None) -> dict:
    """Build a v1 document from metadata available in a DSTE text export.

    Missing DSTE fields are omitted or represented as relative/unknown rather
    than guessed. The resulting document remains useful for CR3BP handoff.
    """
    body_names = body_names or {}
    gm1 = _number(metadata.get("GM1"), "DSTE GM1")
    gm2 = _number(metadata.get("GM2"), "DSTE GM2")
    lstar = _number(metadata.get("lstar"), "DSTE lstar")
    total_mu = gm1 + gm2
    tstar = math.sqrt(lstar ** 3 / total_mu)
    regime = str(metadata.get("regime", "")).lower()
    dynamics_type = "cr3bp" if "cr3bp" in regime else "cr3bp"
    document = from_rows(
        rows,
        model_type="earth_moon_cr3bp" if dynamics_type == "cr3bp" else "unknown",
        frame="CR3BP rotating",
        units={
            "time": "nondimensional",
            "position": "nondimensional",
            "velocity": "nondimensional",
        },
        metadata={
            "source": "DSTE trajectory header",
            "source_metadata": {
                key: value for key, value in metadata.items()
                if key in {"regime", "JC", "rP2"}
            },
        },
    )
    document["model"].update({
        "epoch": {"value": None, "scale": "relative"},
        "normalization": {
            "type": "nondimensional",
            "lstar": lstar,
            "tstar": tstar,
            "vstar": lstar / tstar,
            "source": "derived_from_dste_gm_and_lstar",
        },
        "bodies": {
            "primary": {
                "name": body_names.get("primary"),
                "mu_km3_s2": gm1,
                "name_source": "provided" if "primary" in body_names else "not_provided",
            },
            "secondary": {
                "name": body_names.get("secondary"),
                "mu_km3_s2": gm2,
                "name_source": "provided" if "secondary" in body_names else "not_provided",
            },
        },
        "dynamics": {
            "type": dynamics_type,
            "source": "dste_regime_header",
        },
    })
    return validate_trajectory(document)


def write_document(path, document) -> None:
    """Write a validated trajectory document as YAML or JSON."""
    from pathlib import Path
    import json

    path = Path(path)
    document = validate_trajectory(document)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() in {".yaml", ".yml"}:
        if yaml is None:
            raise ValueError(
                "YAML trajectories require PyYAML; install it with `pip install pyyaml`"
            )
        path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    else:
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def to_rows(document: dict) -> tuple[dict, list[list[float]]]:
    """Flatten validated segments for the existing solver input contract."""
    document = validate_trajectory(document)
    rows = []
    for segment in document["segments"]:
        rows.extend(_rows_from_segment(segment))
    if len(rows) < 2 or not all(a[0] <= b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError(
            "Flattened trajectory segments must have nondecreasing time; "
            "equal boundary times are allowed for linked phases"
        )
    control_lengths = {len(row) for row in rows}
    if control_lengths - {7, 10} or len(control_lengths) > 1:
        raise ValueError(
            "Trajectory controls must be present on every sample or no samples"
        )
    metadata = dict(document.get("metadata", {}))
    model = document.get("model", {})
    bodies = model.get("bodies", {})
    normalization = model.get("normalization", {})
    if metadata.get("source") == "DSTE trajectory header":
        primary = bodies.get("primary", {})
        secondary = bodies.get("secondary", {})
        if "mu_km3_s2" in primary:
            metadata["GM1"] = str(primary["mu_km3_s2"])
        if "mu_km3_s2" in secondary:
            metadata["GM2"] = str(secondary["mu_km3_s2"])
        if "lstar" in normalization:
            metadata["lstar"] = str(normalization["lstar"])
        source_metadata = metadata.get("source_metadata", {})
        for key in ("rP2", "JC", "regime"):
            if key in source_metadata:
                metadata[key] = source_metadata[key]
    return metadata, rows


def _rows_from_segment(segment: dict) -> list[list[float]]:
    rows = []
    for sample in segment["samples"]:
        row = [sample["t"], *sample["state"]]
        if "control" in sample:
            row.extend(sample["control"])
        rows.append(row)
    return rows
