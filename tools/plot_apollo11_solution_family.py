"""Plot an ASSET solution family against the Apollo 11 initial seed."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dste_asset_cli import read_asset_csv, read_seed


CRIMSON = "#9E1B32"
CHARCOAL = "#252525"
GRID = "#E8D5D9"


def main():
    import matplotlib.pyplot as plt

    root = Path(__file__).resolve().parents[1]
    seed_path = root / "examples" / "trajectory_apollo11_horizons_v1.yaml"
    study = root / "runs" / "apollo11_horizons" / "trade_study"
    output = study / "apollo11_solution_family.png"
    _, seed = read_seed(seed_path)
    cases = []
    for report_path in sorted(study.glob("weight_*/solution.report.json")):
        solution_path = report_path.with_name("solution.csv")
        if not solution_path.is_file():
            continue
        report = json.loads(report_path.read_text(encoding="utf-8"))
        _, rows = read_asset_csv(solution_path)
        weight = report.get("objective", {}).get("control_effort_weight")
        cases.append((weight if weight is not None else 1.0, rows))
    if not cases:
        raise FileNotFoundError("No ASSET trade-study solution reports found")

    figure = plt.figure(figsize=(14, 6), constrained_layout=True, facecolor="white")
    axis_3d = figure.add_subplot(1, 2, 1, projection="3d")
    axis_xy = figure.add_subplot(1, 2, 2)
    axis_3d.plot(
        [row[1] for row in seed], [row[2] for row in seed], [row[3] for row in seed],
        color=CHARCOAL, linestyle="--", linewidth=2.0, label="NASA seed",
    )
    axis_xy.plot(
        [row[1] for row in seed], [row[2] for row in seed],
        color=CHARCOAL, linestyle="--", linewidth=2.0, label="NASA seed",
    )

    colors = plt.get_cmap("Reds")
    for index, (weight, rows) in enumerate(cases):
        fraction = index / max(1, len(cases) - 1)
        color = colors(0.45 + 0.45 * fraction)
        label = f"ASSET control weight={weight:g}"
        xyz = ([row[1] for row in rows], [row[2] for row in rows], [row[3] for row in rows])
        axis_3d.plot(*xyz, color=color, linewidth=1.7, label=label)
        axis_xy.plot(xyz[0], xyz[1], color=color, linewidth=1.7, label=label)

    for axis in (axis_3d, axis_xy):
        axis.set_facecolor("white")
    axis_3d.set_xlabel("x (nd)")
    axis_3d.set_ylabel("y (nd)")
    axis_3d.set_zlabel("z (nd)")
    axis_3d.set_title("ASSET family in rotating frame", color=CRIMSON, fontweight="bold")
    axis_xy.set_xlabel("x (nd)")
    axis_xy.set_ylabel("y (nd)")
    axis_xy.set_title("Planar family versus seed", color=CRIMSON, fontweight="bold")
    axis_xy.axis("equal")
    axis_xy.grid(color=GRID, linewidth=0.8)
    axis_3d.legend(loc="best", fontsize=8)
    axis_xy.legend(loc="best", fontsize=8)
    figure.suptitle(
        "Apollo 11 CR3BP reference: initial seed and ASSET solution family",
        color=CRIMSON,
        fontweight="bold",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=200)
    plt.close(figure)
    print(output)


if __name__ == "__main__":
    main()
