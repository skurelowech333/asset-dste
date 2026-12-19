"""DSTE-native trajectory source adapter.

This module contains no ASSET or mission dependencies so other consumers can
use the native DSTE reader without importing the solver.
"""

from __future__ import annotations

import math
import re
from pathlib import Path


def read_dste(path: Path):
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    metadata, rows = {}, []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if "=" in line and not re.match(r"^[+-]?[\d.]", line):
            key, value = line.split("=", 1)
            metadata[key.strip()] = value.strip()
        elif re.match(r"^[+-]?[\d.]", line):
            values = [float(value) for value in line.replace(",", " ").split()]
            if len(values) != 7:
                raise ValueError(f"Expected 7 values in trajectory row; got {len(values)}")
            rows.append(values)
    missing = [key for key in ("GM1", "GM2", "lstar", "regime") if key not in metadata]
    if not rows:
        raise ValueError("No trajectory state rows were found")
    if missing:
        raise ValueError(f"Missing required DSTE metadata: {', '.join(missing)}")
    if not all(math.isfinite(value) for row in rows for value in row):
        raise ValueError("Trajectory contains non-finite values")
    if not all(left[0] < right[0] for left, right in zip(rows, rows[1:])):
        raise ValueError("Trajectory time must be strictly increasing")
    if metadata["regime"].upper() != "P2;TYPE=CR3BP":
        raise ValueError(f"This adapter supports P2 CR3BP only; got {metadata['regime']}")
    return metadata, rows
