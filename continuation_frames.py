"""Frame adapter contract for direct dynamics-continuation solves.

A frame is not only a coordinate label: changing frames changes velocity,
acceleration, and control terms. Continuation uses this interface to prevent
silently optimizing one frame while labeling results as another.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ContinuationFrameError(ValueError):
    """Raised when a frame cannot provide a valid transformed dynamics model."""


class ContinuationFrameAdapter(ABC):
    """Adapter for optimizing the continuation directly in a requested frame."""

    name = "unnamed"

    @abstractmethod
    def build_scaled_ode(
        self,
        *,
        ast: Any,
        ideal_eom: Any,
        full_eom: Any,
        perturbation_scale: float,
    ) -> Any:
        """Return an ASSET ODE whose state and controls use this frame."""

    @abstractmethod
    def seed_to_frame(self, rows: list[list[float]]) -> list[list[float]]:
        """Convert seed rows into this frame before phase construction."""

    @abstractmethod
    def solution_from_frame(self, rows: list[list[float]]) -> list[list[float]]:
        """Convert solution rows to the requested export/visualization frame."""


class ModelFrameAdapter(ContinuationFrameAdapter):
    """Identity adapter for the native coordinates of a model."""

    name = "model"

    def build_scaled_ode(
        self, *, ast, ideal_eom, full_eom, perturbation_scale
    ):
        from ephemeris_models import make_scaled_ode

        return make_scaled_ode(
            ast, ideal_eom, full_eom, perturbation_scale
        )

    def seed_to_frame(self, rows):
        return rows

    def solution_from_frame(self, rows):
        return rows


def validate_frame_adapter(adapter: ContinuationFrameAdapter) -> None:
    required = (
        "build_scaled_ode",
        "seed_to_frame",
        "solution_from_frame",
    )
    missing = [name for name in required if not callable(getattr(adapter, name, None))]
    if missing:
        raise ContinuationFrameError(
            f"frame adapter {adapter!r} is missing: {', '.join(missing)}"
        )
