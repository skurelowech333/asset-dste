#!/usr/bin/env python3
"""Create an animated DSTE-versus-ASSET trajectory comparison GIF."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from dste_asset_cli import read_asset_csv, read_dste


def resample(rows, samples):
    time = np.asarray([row[0] for row in rows], dtype=float)
    target = np.linspace(time[0], time[-1], samples)
    states = np.asarray([row[1:7] for row in rows], dtype=float)
    return target, np.column_stack([
        np.interp(target, time, states[:, index]) for index in range(6)
    ])


def make_gif(args):
    try:
        import matplotlib.pyplot as plt
        from matplotlib.animation import FuncAnimation, PillowWriter
    except ImportError as exc:
        raise RuntimeError("GIF generation requires matplotlib and Pillow") from exc

    dste_metadata, dste_rows = read_dste(args.dste)
    _, asset_rows = read_asset_csv(args.asset)
    dste_time, dste_state = resample(dste_rows, args.frames)
    asset_time, asset_state = resample(asset_rows, args.frames)
    terminal_delta = float(np.linalg.norm(
        dste_state[-1] - asset_state[-1]
    ))
    if args.require_same_terminal and terminal_delta > args.terminal_tolerance:
        raise ValueError(
            f"terminal states differ by {terminal_delta:.6g} nd; "
            "use a dste-terminal mission or increase --terminal-tolerance"
        )
    position_delta = np.linalg.norm(
        dste_state[:, :3] - asset_state[:, :3], axis=1
    )
    gm1 = float(dste_metadata["GM1"].split()[0])
    gm2 = float(dste_metadata["GM2"].split()[0])
    moon_x = 1.0 - gm2 / (gm1 + gm2)
    moon_radius = float(dste_metadata.get("rP2", "0.0045").split()[0])

    all_x = np.concatenate((dste_state[:, 0], asset_state[:, 0]))
    all_y = np.concatenate((dste_state[:, 1], asset_state[:, 1]))
    padding = max(0.03, 0.06 * max(all_x.max() - all_x.min(),
                                    all_y.max() - all_y.min()))

    fig, axis = plt.subplots(figsize=(9.5, 7.0), constrained_layout=True)
    fig.patch.set_facecolor("#0d1117")
    axis.set_facecolor("#0d1117")
    axis.tick_params(colors="#d7dee8")
    for spine in axis.spines.values():
        spine.set_color("#52606d")
    axis.set_xlim(args.x_limits or
                  (all_x.min() - padding, all_x.max() + padding))
    axis.set_ylim(args.y_limits or
                  (all_y.min() - padding, all_y.max() + padding))
    axis.set_aspect("equal")
    axis.set_xlabel("x (nd)", color="#d7dee8")
    axis.set_ylabel("y (nd)", color="#d7dee8")
    axis.grid(alpha=0.22, color="#8b98a8")
    axis.set_title(
        f"{args.dste_label} versus {args.asset_label}"
        + (" (same terminal state)" if args.require_same_terminal else ""),
        color="#f0f3f6", fontsize=15, fontweight="bold", pad=12,
    )

    dste_line, = axis.plot([], [], color="#71b7ff", linewidth=2.0,
                           linestyle="--", zorder=3, label=args.dste_label)
    asset_line, = axis.plot([], [], color="#d6604d", linewidth=2.0,
                            zorder=2, label=args.asset_label)
    dste_marker, = axis.plot([], [], "o", color="#2166ac", markersize=6)
    asset_marker, = axis.plot([], [], "o", color="#d6604d", markersize=6)
    moon_marker, = axis.plot([moon_x], [0.0], marker="o", markersize=7,
                             color="#c9a227", label="Secondary body")
    axis.annotate(
        "secondary body", (moon_x, 0.0), xytext=(8, 8),
        textcoords="offset points", color="#e6c65c", fontsize=9,
    )
    axis.plot(
        [dste_state[0, 0]], [dste_state[0, 1]], marker="o",
        color="#71b7ff", markersize=5, linestyle="None",
    )
    axis.plot(
        [dste_state[-1, 0]], [dste_state[-1, 1]], marker="X",
        color="#71b7ff", markersize=7, linestyle="None",
    )
    axis.text(
        0.02, 0.975, "START", transform=axis.transAxes,
        color="#71b7ff", fontsize=8, va="top",
    )
    axis.text(
        0.02, 0.935, "X = terminal", transform=axis.transAxes,
        color="#ff9381", fontsize=8, va="top",
    )
    time_text = axis.text(
        0.02, 0.90, "", transform=axis.transAxes, va="top", ha="left",
        color="#f0f3f6", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#171d26",
                  edgecolor="#52606d", alpha=0.92),
    )
    delta_text = axis.text(
        0.98, 0.975, "", transform=axis.transAxes, va="top", ha="right",
        color="#f0f3f6", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#171d26",
                  edgecolor="#52606d", alpha=0.92),
    )
    legend = axis.legend(loc="lower left", facecolor="#171d26",
                         edgecolor="#52606d", framealpha=0.95)
    for text in legend.get_texts():
        text.set_color("#f0f3f6")

    def update(frame):
        dste_line.set_data(dste_state[:frame + 1, 0],
                           dste_state[:frame + 1, 1])
        asset_line.set_data(asset_state[:frame + 1, 0],
                            asset_state[:frame + 1, 1])
        dste_marker.set_data([dste_state[frame, 0]], [dste_state[frame, 1]])
        asset_marker.set_data([asset_state[frame, 0]],
                              [asset_state[frame, 1]])
        time_text.set_text(
            f"normalized time: {frame / (args.frames - 1):.1%}\n"
            f"DSTE t={dste_time[frame]:.3f} nd, "
            f"ASSET t={asset_time[frame]:.3f} nd"
        )
        delta_text.set_text(
            f"position delta: {position_delta[frame]:.4f} nd\n"
            f"max delta so far: {position_delta[:frame + 1].max():.4f} nd"
        )
        return (
            dste_line, asset_line, dste_marker, asset_marker,
            moon_marker, time_text, delta_text,
        )

    animation = FuncAnimation(
        fig, update, frames=args.frames, interval=args.interval_ms,
        blit=True,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.output, writer=PillowWriter(fps=args.fps), dpi=args.dpi)
    plt.close(fig)
    print(f"Wrote {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("trajectory_comparison.gif"))
    parser.add_argument(
        "--dste-label", default="DSTE seed",
        help="label for the supplied DSTE trajectory",
    )
    parser.add_argument(
        "--asset-label", default="ASSET refined",
        help="label for the supplied ASSET trajectory",
    )
    parser.add_argument(
        "--x-limits", nargs=2, type=float, metavar=("XMIN", "XMAX"),
        help="fixed x-axis limits, useful for side-by-side comparisons",
    )
    parser.add_argument(
        "--y-limits", nargs=2, type=float, metavar=("YMIN", "YMAX"),
        help="fixed y-axis limits, useful for side-by-side comparisons",
    )
    parser.add_argument("--frames", type=int, default=180)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--interval-ms", type=int, default=33)
    parser.add_argument("--dpi", type=int, default=120)
    parser.add_argument(
        "--require-same-terminal", action="store_true",
        help="fail unless DSTE and ASSET terminal states are within tolerance",
    )
    parser.add_argument(
        "--terminal-tolerance", type=float, default=1.0e-8,
        help="maximum terminal state distance in nondimensional units",
    )
    args = parser.parse_args()
    if args.frames < 2 or args.fps < 1 or args.terminal_tolerance < 0:
        parser.error("invalid frames, fps, or terminal tolerance")
    make_gif(args)


if __name__ == "__main__":
    main()
