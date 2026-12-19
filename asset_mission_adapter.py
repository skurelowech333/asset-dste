"""Reusable bridge helpers for translating mission specs into ASSET objects.

This module deliberately lives beside the DSTE bridge instead of modifying the
ASSET dependency. It provides the generic pieces that ASSET exposes at a
lower level: phase splitting/linking, reference tracking, and common bounds.
"""

from __future__ import annotations

import math


def phase_fractions(phase_specs):
    """Return monotonically increasing seed fractions for phase endpoints."""
    fractions = [0.0]
    for index, spec in enumerate(phase_specs, start=1):
        value = spec.get("end_fraction")
        if value is None:
            value = index / len(phase_specs)
        value = float(value)
        if not 0.0 < value <= 1.0 or value <= fractions[-1]:
            raise ValueError("phase end_fraction values must increase in (0, 1]")
        fractions.append(value)
    if not math.isclose(fractions[-1], 1.0):
        raise ValueError("the final phase must end at end_fraction=1.0")
    return fractions


def split_seed(seed_rows, phase_specs):
    """Split a sampled [state, time, ...] seed at mission phase fractions."""
    if all("start_index" in spec and "end_index" in spec for spec in phase_specs):
        return [
            seed_rows[int(spec["start_index"]):int(spec["end_index"]) + 1]
            for spec in phase_specs
        ]
    fractions = phase_fractions(phase_specs)
    last = len(seed_rows) - 1
    chunks = []
    for start_fraction, end_fraction in zip(fractions, fractions[1:]):
        start = round(start_fraction * last)
        end = round(end_fraction * last)
        chunks.append(seed_rows[start:end + 1])
    return chunks


def add_reference_tracking_objective(
    phase,
    reference,
    arguments_factory,
    weight,
    state_indices=range(6),
    scales=None,
    time_index=6,
):
    """Add a quadratic tracking objective to one ASSET phase.

    The reference is represented by a straight-line chord over this phase.
    Mission phases should therefore be placed at meaningful seed waypoints;
    using several phases gives a piecewise-linear reference with continuous
    ASSET linking.
    """
    if weight <= 0:
        return
    if len(reference) < 2:
        raise ValueError("reference phase requires at least two samples")
    args = arguments_factory(7)
    t0, tf = reference[0][time_index], reference[-1][time_index]
    if not tf > t0:
        raise ValueError("reference phase time must be increasing")
    fraction = (args[time_index] - t0) / (tf - t0)
    scales = scales or [1.0] * len(list(state_indices))
    terms = []
    for scale, index in zip(scales, state_indices):
        expected = reference[0][index] + (
            reference[-1][index] - reference[0][index]
        ) * fraction
        terms.append(((args[index] - expected) / scale) ** 2)
    expression = weight * sum(terms)
    phase.addIntegralObjective(expression, range(7))


def configure_controlled_phase(
    phase,
    position_bound,
    acceleration_bound_nd,
    control_indices=(7, 8, 9),
    position_indices=(0, 1, 2),
):
    """Apply the standard bounded-control and mission-region constraints."""
    for index in control_indices:
        phase.addLUVarBound("Path", index, -acceleration_bound_nd, acceleration_bound_nd)
    for index in position_indices:
        phase.addLUVarBound("Path", index, -position_bound, position_bound)


def apply_path_constraints(phase, constraints):
    """Apply schema-level state/control box constraints to an ASSET phase."""
    for constraint in constraints.get("path", []):
        indices = constraint["indices"]
        lower = constraint["lower"]
        upper = constraint["upper"]
        offset = 7 if constraint["type"] == "control_box" else 0
        for index, lo, hi in zip(indices, lower, upper):
            phase.addLUVarBound("Path", offset + int(index), float(lo), float(hi))


def apply_phase_boundaries(phase, phase_spec, front_state=None, back_state=None):
    """Apply optional phase boundary states without assuming a target type."""
    front = phase_spec.get("initial_state", front_state)
    back = phase_spec.get("final_state", back_state)
    if front is not None:
        phase.addBoundaryValue("Front", list(range(6)), front)
    if back is not None:
        phase.addBoundaryValue("Back", list(range(6)), back)


def link_phases(problem, phases, variables=range(7)):
    """Forward-link state/time variables at every phase boundary."""
    for left, right in zip(phases, phases[1:]):
        problem.addForwardLinkEqualCon(left, right, list(variables))
