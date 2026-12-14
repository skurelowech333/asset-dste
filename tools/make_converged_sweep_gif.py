#!/usr/bin/env python3
"""Animate all converged terminal-state sweep solutions on one plot."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from dste_asset_cli import read_dste


def read_xy(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    time = np.array([float(row["t_nd"]) for row in rows])
    values = np.array([
        [float(row["x_nd"]), float(row["y_nd"])] for row in rows
    ])
    return time, values


def sample_xy(time, values, target_time):
    from scipy.interpolate import CubicSpline
    return np.column_stack([
        CubicSpline(time, values[:, index])(target_time)
        for index in range(values.shape[1])
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("sweep", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("converged_terminal_sweep.gif"))
    parser.add_argument("--frames", type=int, default=180)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--dpi", type=int, default=120)
    args = parser.parse_args()

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    summary = json.loads(
        (args.sweep / "sweep_summary.json").read_text(encoding="utf-8")
    )
    converged = [
        record for record in summary
        if record.get("status") == "terminal_target_met"
    ]
    _, dste_rows = read_dste(args.dste)
    dste_time = np.array([row[0] for row in dste_rows])
    dste_xy = np.array([[row[1], row[2]] for row in dste_rows])
    target_time = np.linspace(dste_time[0], dste_time[-1], args.frames)
    dste_xy = sample_xy(dste_time, dste_xy, target_time)

    solutions = []
    all_xy = [dste_xy]
    for record in converged:
        time, xy = read_xy(args.sweep / record["case"] / "solution.csv")
        sampled = sample_xy(time, xy, target_time)
        solutions.append(sampled)
        all_xy.append(sampled)
    all_xy = np.vstack(all_xy)
    padding = max(0.02, 0.06 * max(np.ptp(all_xy[:, 0]), np.ptp(all_xy[:, 1])))

    background = "#0d1117"
    text = "#edf2f7"
    fig, axis = plt.subplots(figsize=(10, 8), facecolor=background)
    axis.set_facecolor(background)
    axis.set_xlim(all_xy[:, 0].min() - padding, all_xy[:, 0].max() + padding)
    axis.set_ylim(all_xy[:, 1].min() - padding, all_xy[:, 1].max() + padding)
    axis.set_aspect("equal")
    axis.set_xlabel("x (nd)", color=text)
    axis.set_ylabel("y (nd)", color=text)
    axis.tick_params(colors=text)
    axis.grid(alpha=0.22, color="#657384")
    for spine in axis.spines.values():
        spine.set_color("#52606d")
    axis.set_title(
        f"Converged ASSET solutions versus DSTE ({len(solutions)} cases)",
        color=text, fontsize=16, fontweight="bold",
    )
    dste_line, = axis.plot([], [], "--", color="#71b7ff", linewidth=2.8,
                           label="DSTE reference")
    asset_lines = [
        axis.plot(
            [], [], color="#ff6b57", linewidth=1.2, alpha=0.65,
            label="ASSET solutions" if index == 0 else None,
        )[0]
        for index, _ in enumerate(solutions)
    ]
    dste_marker, = axis.plot([], [], "o", color="#71b7ff", markersize=6)
    asset_markers = [
        axis.plot([], [], "o", color="#ff6b57", markersize=3, alpha=0.8)[0]
        for _ in solutions
    ]
    time_text = axis.text(
        0.02, 0.98, "", transform=axis.transAxes, va="top", color=text,
        fontsize=9, bbox=dict(
            boxstyle="round,pad=0.4", facecolor="#171d26",
            edgecolor="#52606d", alpha=0.92,
        ),
    )
    legend = axis.legend(
        loc="upper right", facecolor="#171d26", edgecolor="#52606d",
        framealpha=0.95,
    )
    for legend_text in legend.get_texts():
        legend_text.set_color(text)

    def update(frame):
        dste_line.set_data(dste_xy[:frame + 1, 0], dste_xy[:frame + 1, 1])
        dste_marker.set_data([dste_xy[frame, 0]], [dste_xy[frame, 1]])
        for line, marker, solution in zip(asset_lines, asset_markers, solutions):
            line.set_data(solution[:frame + 1, 0], solution[:frame + 1, 1])
            marker.set_data([solution[frame, 0]], [solution[frame, 1]])
        time_text.set_text(
            f"normalized time: {frame / (args.frames - 1):.1%}\n"
            f"DSTE t={target_time[frame]:.3f} nd"
        )
        return [dste_line, dste_marker, time_text, *asset_lines, *asset_markers]

    animation = FuncAnimation(
        fig, update, frames=args.frames, interval=33, blit=True,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.output, writer=PillowWriter(fps=args.fps), dpi=args.dpi)
    plt.close(fig)
    print(f"Animated {len(solutions)} converged solutions")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
