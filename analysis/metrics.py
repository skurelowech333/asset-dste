"""Model-independent trajectory metrics."""

from __future__ import annotations

import math


def trapezoid_integral(values):
    return sum(
        0.5 * (values[i - 1][1] + values[i][1])
        * (values[i][0] - values[i - 1][0])
        for i in range(1, len(values))
    )


def trajectory_metrics(solution, seed_rows, lstar_m, tstar_s):
    """Return standard deviation and control metrics for a solution."""
    seed_times = [row[0] for row in seed_rows]
    deltas = []
    controls = []
    max_delta = 0.0
    for point in solution:
        t = point[6]
        right = min(__import__("bisect").bisect_left(seed_times, t), len(seed_rows) - 1)
        left = max(right - 1, 0)
        if left == right:
            seed = seed_rows[left][1:7]
        else:
            fraction = (t - seed_rows[left][0]) / (seed_rows[right][0] - seed_rows[left][0])
            seed = [
                seed_rows[left][k] + fraction * (seed_rows[right][k] - seed_rows[left][k])
                for k in range(1, 7)
            ]
        delta = math.sqrt(sum((point[i] - seed[i]) ** 2 for i in range(6)))
        deltas.append((t, delta * delta))
        controls.append((t, sum(value * value for value in point[7:10])))
        max_delta = max(max_delta, delta)
    duration = max(solution[-1][6] - solution[0][6], 1.0e-12)
    return {
        "max_state_delta_from_DSTE_seed_nd": max_delta,
        "rms_state_delta_from_DSTE_seed_nd": math.sqrt(
            trapezoid_integral(deltas) / duration
        ),
        "integrated_control_m_s": math.sqrt(trapezoid_integral(controls))
        * lstar_m / tstar_s,
    }
