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

try:
    import yaml
except ImportError:  # YAML remains optional for JSON-only integrations.
    yaml = None


def load_document(path) -> dict:
    """Load a versioned trajectory document from JSON or safe YAML."""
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
    return validate_trajectory(document)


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
    units = model.get("units")
    if not isinstance(units, dict):
        raise ValueError("Trajectory document requires model.units")
    for name in ("time", "position", "velocity"):
        if not isinstance(units.get(name), str) or not units[name].strip():
            raise ValueError(f"model.units.{name} is required")
    if not isinstance(model.get("frame"), str) or not model["frame"].strip():
        raise ValueError("Trajectory document requires model.frame")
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
        normalized_segments.append({
            **segment,
            "id": segment_id,
            "state_order": list(STATE_ORDER),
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
        "model": {"type": model_type, "frame": frame, "units": units},
        "metadata": metadata or {},
        "segments": [{
            "id": segment_id,
            "state_order": list(STATE_ORDER),
            **({"control_order": list(CONTROL_ORDER)} if rows and len(rows[0]) == 10 else {}),
            "samples": samples,
        }],
    })


def to_rows(document: dict) -> tuple[dict, list[list[float]]]:
    """Flatten validated segments for the existing solver input contract."""
    document = validate_trajectory(document)
    rows = []
    for segment in document["segments"]:
        rows.extend(_rows_from_segment(segment))
    if len(rows) < 2 or not all(a[0] < b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Flattened trajectory segments must have globally increasing time")
    return document.get("metadata", {}), rows


def _rows_from_segment(segment: dict) -> list[list[float]]:
    rows = []
    for sample in segment["samples"]:
        row = [sample["t"], *sample["state"]]
        if "control" in sample:
            row.extend(sample["control"])
        rows.append(row)
    return rows
