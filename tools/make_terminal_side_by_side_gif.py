#!/usr/bin/env python3
"""Create a side-by-side non-terminal versus terminal-state GIF."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from dste_asset_cli import read_asset_csv, read_dste
from make_trajectory_gif import resample


def make_gif(args):
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    metadata, dste_rows = read_dste(args.dste)
    _, nonterminal_rows = read_asset_csv(args.nonterminal)
    _, terminal_rows = read_asset_csv(args.terminal)
    dste_time, dste_state = resample(dste_rows, args.frames)
    nonterminal_time, nonterminal_state = resample(
        nonterminal_rows, args.frames
    )
    terminal_time, terminal_state = resample(terminal_rows, args.frames)

    all_x = np.concatenate((
        dste_state[:, 0], nonterminal_state[:, 0], terminal_state[:, 0],
    ))
    all_y = np.concatenate((
        dste_state[:, 1], nonterminal_state[:, 1], terminal_state[:, 1],
    ))
    padding = max(0.03, 0.06 * max(np.ptp(all_x), np.ptp(all_y)))
    limits = (
        (all_x.min() - padding, all_x.max() + padding),
        (all_y.min() - padding, all_y.max() + padding),
    )

    gm1 = float(metadata["GM1"].split()[0])
    gm2 = float(metadata["GM2"].split()[0])
    moon_x = 1.0 - gm2 / (gm1 + gm2)

    background = "#0d1117"
    text = "#edf2f7"
    blue = "#71b7ff"
    crimson = "#ff6b57"
    gold = "#e6c65c"
    fig, axes = plt.subplots(
        1, 2, figsize=(14, 6.5), facecolor=background,
        constrained_layout=True,
    )
    panels = (
        (axes[0], nonterminal_state, nonterminal_time,
         "Non-terminal target", "ASSET non-terminal"),
        (axes[1], terminal_state, terminal_time,
         "Terminal-state target", "ASSET terminal"),
    )
    animated = []
    for axis, asset_state, asset_time, title, asset_label in panels:
        axis.set_facecolor(background)
        axis.set_xlim(*limits[0])
        axis.set_ylim(*limits[1])
        axis.set_aspect("equal")
        axis.set_xlabel("x (nd)", color=text)
        axis.set_ylabel("y (nd)", color=text)
        axis.set_title(title, color=text, fontweight="bold")
        axis.tick_params(colors=text)
        axis.grid(alpha=0.22, color="#657384")
        for spine in axis.spines.values():
            spine.set_color("#52606d")

        dste_line, = axis.plot(
            [], [], "--", color=blue, linewidth=2.0, label="DSTE integrated",
        )
        asset_line, = axis.plot(
            [], [], color=crimson, linewidth=2.0, label=asset_label,
        )
        dste_marker, = axis.plot([], [], "o", color=blue, markersize=6)
        asset_marker, = axis.plot([], [], "o", color=crimson, markersize=6)
        axis.plot(
            [moon_x], [0.0], "o", color=gold, markersize=7,
            label="Secondary body",
        )
        legend = axis.legend(
            loc="lower left", facecolor="#171d26", edgecolor="#52606d",
            framealpha=0.95, fontsize=8,
        )
        for legend_text in legend.get_texts():
            legend_text.set_color(text)
        info = axis.text(
            0.02, 0.98, "", transform=axis.transAxes, va="top",
            color=text, fontsize=8,
            bbox=dict(
                boxstyle="round,pad=0.4", facecolor="#171d26",
                edgecolor="#52606d", alpha=0.92,
            ),
        )
        animated.append(
            (dste_line, asset_line, dste_marker, asset_marker, info,
             asset_state, asset_time)
        )

    fig.suptitle(
        "DSTE integrated trajectory versus ASSET solutions",
        color=text, fontsize=16, fontweight="bold",
    )

    def update(frame):
        artists = []
        for dste_line, asset_line, dste_marker, asset_marker, info, state, time in animated:
            dste_line.set_data(
                dste_state[:frame + 1, 0], dste_state[:frame + 1, 1]
            )
            asset_line.set_data(
                state[:frame + 1, 0], state[:frame + 1, 1]
            )
            dste_marker.set_data(
                [dste_state[frame, 0]], [dste_state[frame, 1]]
            )
            asset_marker.set_data(
                [state[frame, 0]], [state[frame, 1]]
            )
            delta = np.linalg.norm(
                dste_state[frame, :3] - state[frame, :3]
            )
            info.set_text(
                f"normalized time: {frame / (args.frames - 1):.1%}\n"
                f"DSTE t={dste_time[frame]:.3f} nd\n"
                f"ASSET t={time[frame]:.3f} nd\n"
                f"position delta: {delta:.4f} nd"
            )
            artists.extend(
                (dste_line, asset_line, dste_marker, asset_marker, info)
            )
        return artists

    animation = FuncAnimation(
        fig, update, frames=args.frames, interval=args.interval_ms, blit=True,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.output, writer=PillowWriter(fps=args.fps), dpi=args.dpi)
    plt.close(fig)
    print(f"Wrote {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("nonterminal", type=Path)
    parser.add_argument("terminal", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("terminal_vs_nonterminal_side_by_side.gif"))
    parser.add_argument("--frames", type=int, default=180)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--interval-ms", type=int, default=33)
    parser.add_argument("--dpi", type=int, default=120)
    args = parser.parse_args()
    if args.frames < 2 or args.fps < 1:
        parser.error("frames and fps must be positive")
    make_gif(args)


if __name__ == "__main__":
    main()
