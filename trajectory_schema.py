"""Versioned DSTE-ASSET trajectory interchange contract.

The interchange format deliberately keeps samples as plain JSON values so it
can be produced by DSTE and consumed by Python, Java, or C++ without relying
on a Python-specific serialization format.
"""

from __future__ import annotations

import math
from typing import Any

SCHEMA = "dste-asset-trajectory-v1"
STATE_ORDER = ("x", "y", "z", "vx", "vy", "vz")
CONTROL_ORDER = ("ux", "uy", "uz")
CONTINUITY_VALUES = {"continuous", "jump_allowed", "not_applicable"}

try:
    import yaml
except ImportError:  # YAML remains optional for JSON-only integrations.
    yaml = None


def parse_document(path) -> dict:
    """Parse a trajectory document from JSON or safe YAML."""
    from pathlib import Path
    import json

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
    """Load and validate a versioned trajectory document."""
    return validate_trajectory(parse_document(path))


def validate_document(document: Any, *, formal: bool = False) -> dict:
    """Validate a trajectory semantically and, optionally, against its JSON Schema."""
    normalized = validate_trajectory(document)
    if formal:
        import json
        from pathlib import Path

        from jsonschema import Draft7Validator

        schema_path = (
            Path(__file__).resolve().parent
            / "schemas"
            / "dste-asset-trajectory-v1.schema.json"
        )
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = Draft7Validator(schema)
        errors = sorted(
            validator.iter_errors(document),
            key=lambda error: tuple(str(part) for part in error.absolute_path),
        )
        if errors:
            error = errors[0]
            location = ".".join(str(part) for part in error.absolute_path)
            where = f" at {location}" if location else ""
            raise ValueError(
                f"Trajectory does not conform to JSON Schema{where}: {error.message}"
            )
    return normalized


def validate_file(path, *, formal: bool = True) -> dict:
    """Parse and validate a trajectory file, including its JSON Schema by default."""
    return validate_document(parse_document(path), formal=formal)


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
        for field in ("time", "position", "velocity", "mass"):
            value = continuity.get(field, "continuous")
            if value not in CONTINUITY_VALUES:
                raise ValueError(
                    f"{name}.continuity_to_next.{field} must be one of "
                    f"{sorted(CONTINUITY_VALUES)}"
                )
        normalized_segments.append({
            **segment,
            "id": segment_id,
            "state_order": list(STATE_ORDER),
            "continuity_to_next": {
                field: continuity.get(field, "continuous")
                for field in ("time", "position", "velocity", "mass")
            },
            "samples": [
                {
                    "t": row[0],
                    "state": row[1:7],
                    **({"control": row[7:10]} if len(row) == 10 else {}),
                }
                for row in rows
            ],
        })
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
    if len(rows) < 2 or not all(a[0] < b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Flattened trajectory segments must have globally increasing time")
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
