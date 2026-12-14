#!/usr/bin/env python3
"""Create a synchronized technical diagnostic GIF for DSTE versus ASSET."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from dste_asset_cli import read_asset_csv, read_dste
from make_trajectory_gif import resample


def make_diagnostic_gif(args):
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    _, dste_rows = read_dste(args.dste)
    asset_columns, asset_rows = read_asset_csv(args.asset)
    dste_time, dste_state = resample(dste_rows, args.frames)
    asset_time, asset_state = resample(asset_rows, args.frames)

    raw_asset = np.asarray(asset_rows, dtype=float)
    position_error = np.linalg.norm(
        dste_state[:, :3] - asset_state[:, :3], axis=1
    )
    velocity_error = np.linalg.norm(
        dste_state[:, 3:6] - asset_state[:, 3:6], axis=1
    )
    controls = None
    if all(name in asset_columns for name in ("ux_nd", "uy_nd", "uz_nd")):
        controls = asset_state[:, :0]  # Keep the frame count/type explicit.
        control_indices = [asset_columns.index(name) for name in
                           ("ux_nd", "uy_nd", "uz_nd")]
        controls = np.column_stack([
            np.interp(asset_time, raw_asset[:, 0], raw_asset[:, index])
            for index in control_indices
        ])

    crimson = "#ff6b57"
    blue = "#71b7ff"
    gold = "#e6c65c"
    text = "#edf2f7"
    grid = "#657384"
    background = "#0d1117"
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), facecolor=background,
                             constrained_layout=True)
    for axis in axes.flat:
        axis.set_facecolor(background)
        axis.tick_params(colors=text, labelsize=8)
        axis.grid(alpha=0.22, color=grid)
        for spine in axis.spines.values():
            spine.set_color("#52606d")
        axis.xaxis.label.set_color(text)
        axis.yaxis.label.set_color(text)
        axis.title.set_color(text)

    traj, error, state, control = axes.flat
    all_x = np.r_[dste_state[:, 0], asset_state[:, 0]]
    all_y = np.r_[dste_state[:, 1], asset_state[:, 1]]
    pad = max(0.03, 0.06 * max(np.ptp(all_x), np.ptp(all_y)))
    traj.set_xlim(all_x.min() - pad, all_x.max() + pad)
    traj.set_ylim(all_y.min() - pad, all_y.max() + pad)
    traj.set_aspect("equal")
    traj.set_title("Rotating-frame trajectory", fontweight="bold")
    traj.set_xlabel("x (nd)")
    traj.set_ylabel("y (nd)")
    error.set_title("DSTE-to-ASSET error", fontweight="bold")
    error.set_xlabel("normalized time")
    error.set_ylabel("error (nd)")
    error.set_xlim(0, 1)
    error.set_ylim(0, max(1e-6, position_error.max() * 1.12))
    state.set_title("Position histories", fontweight="bold")
    state.set_xlabel("normalized time")
    state.set_ylabel("state (nd)")
    state.set_xlim(0, 1)
    state.set_ylim(
        min(dste_state[:, :3].min(), asset_state[:, :3].min()),
        max(dste_state[:, :3].max(), asset_state[:, :3].max()),
    )
    control.set_title("Control effort and limits", fontweight="bold")
    control.set_xlabel("normalized time")
    control.set_ylabel("control (nd)")
    control.set_xlim(0, 1)
    if controls is not None:
        control.set_ylim(min(controls.min() * 1.15, -1e-8),
                         max(controls.max() * 1.15, 1e-8))
    else:
        control.text(0.5, 0.5, "No controls in ASSET CSV",
                     color=text, ha="center", va="center",
                     transform=control.transAxes)

    d_line, = traj.plot([], [], color=blue, label="DSTE seed", linewidth=1.3)
    a_line, = traj.plot([], [], color=crimson, label="ASSET LGL nodes",
                        linewidth=2.0)
    raw_points, = traj.plot([], [], "o", color=gold, markersize=2.5,
                            alpha=0.8, label="ASSET nodes")
    traj.legend(facecolor="#171d26", edgecolor="#52606d",
                labelcolor=text, fontsize=8)
    p_error, = error.plot([], [], color=crimson, label="position error")
    v_error, = error.plot([], [], color=gold, label="velocity error")
    error.legend(facecolor="#171d26", edgecolor="#52606d",
                 labelcolor=text, fontsize=8)
    state_lines = [
        state.plot([], [], color=color, linewidth=1.2, label=label)[0]
        for color, label in ((blue, "DSTE x"), (crimson, "ASSET x"),
                             ("#8bd49c", "DSTE y"), ("#d9a6ff", "ASSET y"))
    ]
    state.legend(facecolor="#171d26", edgecolor="#52606d",
                 labelcolor=text, fontsize=8, ncol=2)
    control_lines = []
    if controls is not None:
        control_lines = [
            control.plot([], [], color=color, label=label)[0]
            for color, label in zip((crimson, "#8bd49c", "#71b7ff"),
                                    ("ux", "uy", "uz"))
        ]
        control.legend(facecolor="#171d26", edgecolor="#52606d",
                       labelcolor=text, fontsize=8)

    phase_lines = [axis.axvline(0.5, color=gold, linestyle="--",
                                alpha=0.5) for axis in axes.flat]
    info = fig.text(0.5, 0.015, "", color=text, ha="center", fontsize=10)
    fig.suptitle("DSTE to ASSET technical diagnostics", color=text,
                 fontsize=16, fontweight="bold")

    def update(frame):
        fraction = frame / (args.frames - 1)
        d_line.set_data(dste_state[:frame + 1, 0],
                        dste_state[:frame + 1, 1])
        a_line.set_data(asset_state[:frame + 1, 0],
                        asset_state[:frame + 1, 1])
        node_count = min(len(raw_asset), max(1, round(fraction * len(raw_asset))))
        raw_points.set_data(raw_asset[:node_count, 1],
                            raw_asset[:node_count, 2])
        p_error.set_data(np.linspace(0, fraction, frame + 1),
                         position_error[:frame + 1])
        v_error.set_data(np.linspace(0, fraction, frame + 1),
                         velocity_error[:frame + 1])
        state_lines[0].set_data(np.linspace(0, fraction, frame + 1),
                                dste_state[:frame + 1, 0])
        state_lines[1].set_data(np.linspace(0, fraction, frame + 1),
                                asset_state[:frame + 1, 0])
        state_lines[2].set_data(np.linspace(0, fraction, frame + 1),
                                dste_state[:frame + 1, 1])
        state_lines[3].set_data(np.linspace(0, fraction, frame + 1),
                                asset_state[:frame + 1, 1])
        for line, index in zip(control_lines, range(3)):
            line.set_data(np.linspace(0, fraction, frame + 1),
                          controls[:frame + 1, index])
        info.set_text(
            f"t = {asset_time[frame]:.4f} nd   |   "
            f"position error = {position_error[frame]:.5f} nd   |   "
            f"velocity error = {velocity_error[frame]:.5f} nd   |   "
            f"phase = {'outbound' if fraction < 0.5 else 'arrival'}"
        )
        return (d_line, a_line, raw_points, p_error, v_error,
                *state_lines, *control_lines, info, *phase_lines)

    animation = FuncAnimation(fig, update, frames=args.frames,
                              interval=args.interval_ms, blit=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.output, writer=PillowWriter(fps=args.fps),
                   dpi=args.dpi)
    plt.close(fig)
    print(f"Wrote {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("trajectory_diagnostic.gif"))
    parser.add_argument("--frames", type=int, default=180)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--interval-ms", type=int, default=33)
    parser.add_argument("--dpi", type=int, default=120)
    args = parser.parse_args()
    make_diagnostic_gif(args)


if __name__ == "__main__":
    main()
