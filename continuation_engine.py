"""Reusable continuation orchestration independent of ASSET model details."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional


@dataclass
class ContinuationStage:
    """Result and diagnostics for one continuation value."""

    parameter: float
    solution: object
    terminal_residual: float
    converged: bool
    metadata: dict = field(default_factory=dict)


class ContinuationError(RuntimeError):
    """Raised when a continuation stage cannot be accepted."""


class ContinuationEngine:
    """Carry a solved trajectory through a sequence of model parameters.

    The solver callback owns model construction and optimization. This class
    only manages ordering, state hand-off, acceptance, and failure policy.
    """

    def __init__(
        self,
        values: Iterable[float],
        *,
        on_failure: str = "stop",
        min_step: float = 1.0e-3,
        max_retries: int = 8,
    ):
        self.values = [float(value) for value in values]
        if not self.values:
            raise ValueError("continuation schedule must contain at least one value")
        if on_failure not in {"stop", "raise", "retry_with_smaller_step"}:
            raise ValueError(
                "on_failure must be stop, raise, or retry_with_smaller_step"
            )
        if min_step <= 0.0 or max_retries < 1:
            raise ValueError("min_step must be positive and max_retries >= 1")
        self.on_failure = on_failure
        self.min_step = float(min_step)
        self.max_retries = int(max_retries)

    def run(
        self,
        initial_guess,
        solve_stage: Callable[[float, object], ContinuationStage],
        *,
        persist_stage: Optional[Callable[[ContinuationStage], None]] = None,
    ) -> list[ContinuationStage]:
        stages = []
        guess = initial_guess
        pending = list(self.values)
        retries = {}
        previous_value = None
        index = 0
        while index < len(pending):
            value = pending[index]
            stage = solve_stage(value, guess)
            if stage.parameter != value:
                raise ValueError("stage result parameter does not match schedule")
            if stage.converged:
                stages.append(stage)
                guess = stage.solution
                if persist_stage is not None:
                    persist_stage(stage)
                previous_value = value
                index += 1
                continue
            stages.append(stage)
            if self.on_failure == "raise":
                raise ContinuationError(
                    f"continuation failed at parameter {value:g}"
                )
            if self.on_failure == "retry_with_smaller_step":
                count = retries.get(value, 0)
                lower = 0.0 if previous_value is None else previous_value
                midpoint = lower + 0.5 * (value - lower)
                if count < self.max_retries and value - lower > self.min_step:
                    retries[value] = count + 1
                    pending.insert(index, midpoint)
                    continue
            break
        return stages
