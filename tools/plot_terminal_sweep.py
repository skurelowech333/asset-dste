#!/usr/bin/env python3
"""Plot all terminal-state sweep trajectories as a small-multiple grid."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from dste_asset_cli import read_dste


def read_solution(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return np.array([[float(row["x_nd"]), float(row["y_nd"])] for row in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dste", type=Path)
    parser.add_argument("sweep", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("terminal_sweep_trajectories.png"))
    args = parser.parse_args()

    import matplotlib.pyplot as plt

    summary = json.loads(
        (args.sweep / "sweep_summary.json").read_text(encoding="utf-8")
    )
    _, dste_rows = read_dste(args.dste)
    dste = np.array([[row[1], row[2]] for row in dste_rows])
    fig, axes = plt.subplots(5, 5, figsize=(15, 14), sharex=True, sharey=True)
    fig.patch.set_facecolor("#0d1117")
    for axis, record in zip(axes.flat, summary):
        axis.set_facecolor("#0d1117")
        case_dir = args.sweep / record["case"]
        solution = read_solution(case_dir / "solution.csv")
        axis.plot(dste[:, 0], dste[:, 1], "--", color="#71b7ff",
                  linewidth=0.9)
        color = "#ff6b57" if record.get("status") == "terminal_target_met" else "#e6c65c"
        axis.plot(solution[:, 0], solution[:, 1], color=color, linewidth=1.1)
        axis.plot([dste[-1, 0]], [dste[-1, 1]], "X", color="#71b7ff",
                  markersize=3)
        axis.plot([solution[-1, 0]], [solution[-1, 1]], "o", color=color,
                  markersize=3)
        residual = record.get("terminal_target_residual_nd")
        title = (
            f"w={record['seed_tracking_weight']:g}, "
            f"b={record['position_bound_nd']:g}\n"
            f"{record.get('status', 'unknown').replace('terminal_target_', '')}, "
            f"res={residual:.3g}" if residual is not None else "no report"
        )
        axis.set_title(title, color="#edf2f7", fontsize=7)
        axis.tick_params(colors="#aeb8c4", labelsize=6)
        axis.grid(alpha=0.18, color="#657384")
        for spine in axis.spines.values():
            spine.set_color("#52606d")

    for axis in axes[-1, :]:
        axis.set_xlabel("x (nd)", color="#edf2f7", fontsize=8)
    for axis in axes[:, 0]:
        axis.set_ylabel("y (nd)", color="#edf2f7", fontsize=8)
    fig.suptitle(
        "DSTE-terminal seed-tracking / position-bound sweep\n"
        "blue dashed = DSTE integrated, red = converged ASSET, gold = missed target",
        color="#edf2f7", fontsize=15, fontweight="bold",
    )
    fig.supxlabel("All panels use common axes", color="#aeb8c4", fontsize=9)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
