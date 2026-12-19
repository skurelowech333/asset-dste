"""Solve a family of CR3BP trajectories with one common terminal state.

Each case starts from a different interior perturbation of the same DSTE
seed. The first and last states are unchanged, so every ASSET solve has the
same terminal target and the family reflects different ways of getting there.
"""

from __future__ import annotations

import copy
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dste_asset import Mission, TradeCase, TradeStudy
from dste_asset.trajectory_schema import parse_document, write_document


MODES = {
    "nominal": {},
    "high_arc": {"y": 0.025},
    "low_arc": {"y": -0.025},
    "out_of_plane": {"z": 0.012},
}


def main_family():
    root = Path(__file__).resolve().parents[1]
    source = root / "examples" / "trajectory_cr3bp_v1.yaml"
    base_mission_path = root / "examples" / "mission_cr3bp_yaml.yaml"
    base_document = parse_document(source)
    output = root / "runs" / "cr3bp_same_terminal_family"
    output.mkdir(parents=True, exist_ok=True)
    records = []

    for mode, offsets in MODES.items():
        case = output / mode
        case.mkdir(parents=True, exist_ok=True)
        document = copy.deepcopy(base_document)
        samples = document["segments"][0]["samples"]
        for index, sample in enumerate(samples):
            phase = index / max(1, len(samples) - 1)
            shape = math.sin(math.pi * phase)
            for component, amplitude in offsets.items():
                state_index = {"x": 0, "y": 1, "z": 2}[component]
                sample["state"][state_index] += amplitude * shape
        seed = case / "seed.yaml"
        write_document(seed, document)
        with (case / "seed.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd"))
            for sample in samples:
                writer.writerow([sample["t"], *sample["state"]])

        mission = (
            Mission.from_file(base_mission_path)
            .use_seed(seed, format="yaml")
            .set_target_state([0.875, -0.03, 0.0, -0.015, 0.035, 0.0])
        )
        records.append((mode, seed, mission))

    results = TradeStudy([
        TradeCase(mode, mission) for mode, _, mission in records
    ]).run(output)
    records = [
        {
            **result,
            "mode": mode,
            "seed": str(seed),
            "solution": str(output / mode / "solution.csv"),
        }
        for result, (mode, seed, _) in zip(results, records)
    ]
    summary = output / "summary.json"
    summary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    plot_family(records, output / "trajectory_family.png")
    print(f"Wrote {summary}")
    print(f"Wrote {output / 'trajectory_family.png'}")


def read_csv_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return [
        [float(row[name]) for name in (
            "t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd"
        )]
        for row in rows
    ]


def plot_family(records, output):
    import matplotlib.pyplot as plt

    colors = {
        "nominal": "#9E1B32",
        "high_arc": "#C94F64",
        "low_arc": "#6B1222",
        "out_of_plane": "#252525",
    }
    figure = plt.figure(figsize=(14, 6), constrained_layout=True, facecolor="white")
    axis_3d = figure.add_subplot(1, 2, 1, projection="3d")
    axis_xy = figure.add_subplot(1, 2, 2)
    for record in records:
        color = colors[record["mode"]]
        seed = read_csv_rows(record["seed"].replace("seed.yaml", "seed.csv"))
        solution = read_csv_rows(record["solution"])
        # The seed is dashed and translucent; the ASSET solution is solid.
        axis_3d.plot(
            [row[1] for row in seed], [row[2] for row in seed],
            [row[3] for row in seed], color=color, alpha=0.25,
            linestyle="--", linewidth=1.0,
        )
        axis_xy.plot(
            [row[1] for row in seed], [row[2] for row in seed],
            color=color, alpha=0.25, linestyle="--", linewidth=1.0,
        )
        label = f"ASSET: {record['mode']}"
        axis_3d.plot(
            [row[1] for row in solution], [row[2] for row in solution],
            [row[3] for row in solution], color=color, linewidth=2.0,
            label=label,
        )
        axis_xy.plot(
            [row[1] for row in solution], [row[2] for row in solution],
            color=color, linewidth=2.0, label=label,
        )
        axis_3d.scatter(
            [solution[-1][1]], [solution[-1][2]], [solution[-1][3]],
            color=color, edgecolors="white", s=30,
        )
        axis_xy.scatter(
            [solution[-1][1]], [solution[-1][2]],
            color=color, edgecolors="white", s=30,
        )
    axis_3d.set_xlabel("x (nd)")
    axis_3d.set_ylabel("y (nd)")
    axis_3d.set_zlabel("z (nd)")
    axis_3d.set_title("Same terminal state, different ASSET paths",
                       color="#9E1B32", fontweight="bold")
    axis_xy.set_xlabel("x (nd)")
    axis_xy.set_ylabel("y (nd)")
    axis_xy.set_title("Common target in the planar projection",
                      color="#9E1B32", fontweight="bold")
    axis_xy.axis("equal")
    axis_xy.grid(color="#E8D5D9", linewidth=0.8)
    axis_3d.legend(fontsize=8)
    axis_xy.legend(fontsize=8)
    figure.suptitle(
        "CR3BP trajectory family from perturbed initial seeds",
        color="#9E1B32", fontweight="bold",
    )
    figure.savefig(output, dpi=200)
    plt.close(figure)


if __name__ == "__main__":
    main_family()
