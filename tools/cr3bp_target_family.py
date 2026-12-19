"""Generate a genuine ASSET trajectory family by varying terminal y target."""

from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dste_asset_cli import main, read_seed
from dste_asset.mission_config import load_mission, write_mission


TARGET_Y = (-0.05, -0.03, -0.01)


def main_family():
    import matplotlib.pyplot as plt

    root = Path(__file__).resolve().parents[1]
    seed = root / "examples" / "trajectory_cr3bp_v1.yaml"
    base_path = root / "examples" / "mission_cr3bp_yaml.yaml"
    base = load_mission(base_path)
    output = root / "runs" / "cr3bp_target_family"
    output.mkdir(parents=True, exist_ok=True)
    _, seed_rows = read_seed(seed)
    records = []

    for target_y in TARGET_Y:
        case = output / f"target_y_{target_y:g}".replace("-", "m").replace(".", "p")
        case.mkdir(parents=True, exist_ok=True)
        mission = dict(base)
        mission["seed"] = dict(base["seed"])
        mission["seed"]["path"] = str(seed)
        mission["target"] = {
            "type": "user-state",
            "options": {
                "state": [0.875, target_y, 0.0, -0.015, 0.035, 0.0]
            },
        }
        mission_path = case / "mission.yaml"
        write_mission(mission_path, mission)
        solution = case / "solution.csv"
        with contextlib.redirect_stdout(io.StringIO()):
            code = main([
                "refine", str(seed), "--mission", str(mission_path),
                "--target", "user-state", "--output", str(solution),
            ])
        report_path = solution.with_suffix(".report.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        records.append({
            "target_y": target_y,
            "return_code": code,
            "result_classification": report.get("result_classification"),
            "terminal_target_residual_nd": report.get("terminal_target_residual_nd"),
            "solution": str(solution),
            "report": str(report_path),
        })

    (output / "summary.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )
    _plot(seed_rows, records, output / "trajectory_family.png")
    print(output / "trajectory_family.png")


def _plot(seed_rows, records, output):
    import matplotlib.pyplot as plt

    figure = plt.figure(figsize=(13, 5.5), constrained_layout=True, facecolor="white")
    axis_3d = figure.add_subplot(1, 2, 1, projection="3d")
    axis_xy = figure.add_subplot(1, 2, 2)
    axis_3d.plot(
        [row[1] for row in seed_rows], [row[2] for row in seed_rows],
        [row[3] for row in seed_rows], color="#252525", linestyle="--",
        linewidth=2.0, label="initial DSTE seed",
    )
    axis_xy.plot(
        [row[1] for row in seed_rows], [row[2] for row in seed_rows],
        color="#252525", linestyle="--", linewidth=2.0, label="initial DSTE seed",
    )
    colors = plt.get_cmap("Reds")
    for index, record in enumerate(records):
        _, rows = _read_asset(record["solution"])
        color = colors(0.45 + 0.45 * index / max(1, len(records) - 1))
        label = f"ASSET y_f={record['target_y']:g}"
        axis_3d.plot(
            [row[1] for row in rows], [row[2] for row in rows],
            [row[3] for row in rows], color=color, linewidth=1.8, label=label,
        )
        axis_xy.plot(
            [row[1] for row in rows], [row[2] for row in rows],
            color=color, linewidth=1.8, label=label,
        )
    axis_3d.set_xlabel("x (nd)")
    axis_3d.set_ylabel("y (nd)")
    axis_3d.set_zlabel("z (nd)")
    axis_3d.set_title("CR3BP target family", color="#9E1B32", fontweight="bold")
    axis_xy.set_xlabel("x (nd)")
    axis_xy.set_ylabel("y (nd)")
    axis_xy.set_title("Terminal y-target family", color="#9E1B32", fontweight="bold")
    axis_xy.axis("equal")
    axis_xy.grid(color="#E8D5D9", linewidth=0.8)
    axis_3d.legend(fontsize=8)
    axis_xy.legend(fontsize=8)
    figure.savefig(output, dpi=200)
    plt.close(figure)


def _read_asset(path):
    import csv
    with Path(path).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return None, [
        [float(row[name]) for name in ("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd")]
        for row in rows
    ]


if __name__ == "__main__":
    main_family()
