"""Plot all saved dynamics-continuation stages in one model-frame figure."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        return [
            (
                float(row["t_nd"]),
                float(row["x_nd"]),
                float(row["y_nd"]),
                float(row["z_nd"]),
            )
            for row in reader
        ]


def plot_family(run_dir: Path, output: Path, frame: str = "eppr", include_seed: bool = True):
    if frame == "cr3bp":
        reference_path = run_dir / "seed.csv"
        pattern = "continuation_scale_*.csv"
        title = "Continuation stages in the original CR3BP frame"
        x_title, z_title = "CR3BP rotating frame: x-y", "CR3BP rotating frame: x-z"
    else:
        reference_path = run_dir / "seed_model_frame.csv"
        pattern = "continuation_scale_*.csv"
        title = "EPPR dynamics-continuation stages"
        x_title, z_title = "EPPR continuation: x-y", "EPPR continuation: x-z"
    reference = read_csv(reference_path) if include_seed else []
    stage_files = sorted(
        [path for path in run_dir.glob(pattern)
         if not path.name.endswith("_cr3bp.csv")],
        key=lambda path: float(
            path.stem.replace("continuation_scale_", "").replace("_cr3bp", "")
        ),
    )
    if not stage_files:
        raise FileNotFoundError(f"No continuation stage files in {run_dir}")

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), constrained_layout=True)
    colors = plt.get_cmap("viridis")(np.linspace(0.08, 0.95, len(stage_files)))

    if include_seed:
        axes[0].plot(
            [row[1] for row in reference],
            [row[2] for row in reference],
            color="#2166ac",
            linewidth=2.0,
            linestyle="--",
            label="DSTE seed",
        )
        axes[1].plot(
            [row[1] for row in reference],
            [row[3] for row in reference],
            color="#2166ac",
            linewidth=2.0,
            linestyle="--",
            label="DSTE seed",
        )

    for color, path in zip(colors, stage_files):
        scale = path.stem.replace("continuation_scale_", "").replace("_cr3bp", "")
        rows = read_csv(path)
        label = f"alpha = {float(scale):g}"
        for axis, ordinate in ((axes[0], 2), (axes[1], 3)):
            axis.plot(
                [row[1] for row in rows],
                [row[ordinate] for row in rows],
                color=color,
                linewidth=2.0,
                label=label,
            )

    axes[0].set_title(x_title)
    axes[0].set_xlabel("x (nd)")
    axes[0].set_ylabel("y (nd)")
    axes[1].set_title(z_title)
    axes[1].set_xlabel("x (nd)")
    axes[1].set_ylabel("z (nd)")
    for axis in axes:
        axis.grid(alpha=0.25)
        axis.axis("equal")
    axes[1].legend(loc="best", fontsize=9)
    fig.suptitle(title + (" (without DSTE reference)" if not include_seed else ""))
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return stage_files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--frame", choices=("eppr", "cr3bp"), default="eppr")
    parser.add_argument("--no-seed", action="store_true")
    args = parser.parse_args()
    output = args.output or args.run_dir / "plots" / "continuation_family.png"
    stages = plot_family(args.run_dir, output, args.frame, not args.no_seed)
    print(f"Wrote {output}")
    print(f"Stages plotted: {len(stages)}")


if __name__ == "__main__":
    main()
