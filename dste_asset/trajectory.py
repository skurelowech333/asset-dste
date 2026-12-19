"""Source-neutral trajectory loading API."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .dste_source import read_dste
from .trajectory_schema import NormalizedTrajectory, parse_document


def load_trajectory(source: str | Path | dict[str, Any]) -> NormalizedTrajectory:
    """Load a versioned YAML/JSON or native DSTE trajectory.

    Versioned documents retain their segments and model metadata. Native DSTE
    input is wrapped in the same normalized object after source parsing.
    """
    if isinstance(source, dict):
        return NormalizedTrajectory.from_document(source)
    path = Path(source).resolve()
    if path.suffix.lower() in {".yaml", ".yml", ".json"}:
        document = parse_document(path)
        if isinstance(document, dict) and document.get("schema"):
            return NormalizedTrajectory.from_document(document)
    metadata, rows = read_dste(path)
    from .trajectory_schema import from_dste

    return NormalizedTrajectory.from_document(from_dste(metadata, rows))


__all__ = ["NormalizedTrajectory", "load_trajectory"]
