#!/usr/bin/env python3
"""Plot every converged terminal-state sweep trajectory against DSTE."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from dste_asset_cli import read_dste


def read_xy(path, samples):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    time = np.array([float(row["t_nd"]) for row in rows])
    values = np.array([
        [float(row["x_nd"]), float(row["y_nd"])] for row in rows
    ])
    if samples <= len(rows):
        return values
    from scipy.interpolate import CubicSpline
    dense_time = np.linspace(time[0], time[-1], samples)
    return np.column_stack([
        CubicSpline(time, values[:, index])(dense_time)
        for index in range(values.shape[1])
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("sweep", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("converged_terminal_sweep.png"))
    parser.add_argument("--samples", type=int, default=2000,
                        help="samples used to render each ASSET trajectory")
    args = parser.parse_args()

    import matplotlib.pyplot as plt
    summary = json.loads(
        (args.sweep / "sweep_summary.json").read_text(encoding="utf-8")
    )
    _, dste_rows = read_dste(args.dste)
    dste = np.array([[row[1], row[2]] for row in dste_rows])
    converged = [
        record for record in summary
        if record.get("status") == "terminal_target_met"
    ]
    fig, axis = plt.subplots(figsize=(12, 8), facecolor="#0d1117")
    axis.set_facecolor("#0d1117")
    axis.plot(
        dste[:, 0], dste[:, 1], color="#71b7ff", linewidth=3.0,
        linestyle="--", label="DSTE integrated",
    )
    for record in converged:
        solution = read_xy(args.sweep / record["case"] / "solution.csv",
                           args.samples)
        axis.plot(
            solution[:, 0], solution[:, 1],
            color="#ff6b57", linewidth=1.2, alpha=0.65,
        )

    axis.set_title(
        f"Converged ASSET solutions versus DSTE ({len(converged)} cases)",
        color="#edf2f7", fontsize=16, fontweight="bold",
    )
    axis.set_xlabel("x (nd)", color="#edf2f7")
    axis.set_ylabel("y (nd)", color="#edf2f7")
    axis.tick_params(colors="#c7d0da")
    axis.grid(alpha=0.22, color="#657384")
    axis.set_aspect("equal")
    for spine in axis.spines.values():
        spine.set_color("#52606d")

    legend = axis.legend(
        handles=[
            plt.Line2D([0], [0], color="#71b7ff", linestyle="--",
                       linewidth=3, label="DSTE reference"),
            plt.Line2D([0], [0], color="#ff6b57", linewidth=2,
                       label="ASSET solutions"),
        ],
        loc="upper right", facecolor="#171d26",
        edgecolor="#52606d", framealpha=0.95,
    )
    for text in legend.get_texts():
        text.set_color("#edf2f7")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Plotted {len(converged)} converged trajectories")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
