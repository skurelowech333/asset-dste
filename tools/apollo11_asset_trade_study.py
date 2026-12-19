"""Run an ASSET trade study on the Apollo 11 CR3BP reference.

This is intentionally a small, inspectable example of calling the bridge's
ASSET-backed refine API repeatedly while changing the seed-tracking objective.
The real Horizons reference is used as the initial guess; each result is
reported separately rather than silently selecting a preferred case.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dste_asset import Mission, TradeCase, TradeStudy
from dste_asset_cli import main


WEIGHTS = (0.01, 0.1, 1.0, 10.0)


def run_trade_study(output_dir: Path):
    root = Path(__file__).resolve().parents[1]
    seed = root / "examples" / "trajectory_apollo11_horizons_v1.yaml"
    mission = root / "examples" / "mission_apollo11_horizons.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)
    cases = []

    for weight in WEIGHTS:
        case = output_dir / f"weight_{weight:g}".replace(".", "p")
        case.mkdir(parents=True, exist_ok=True)
        case_mission = Mission.from_file(mission).use_seed(seed, format="yaml")
        for term in case_mission.specification["objective"]["terms"]:
            if term.get("type") == "control_effort":
                term["weight"] = weight
        cases.append(TradeCase(case.name, case_mission))

    results = TradeStudy(cases).run(output_dir)
    records = []
    for result, weight in zip(results, WEIGHTS):
        case = output_dir / f"weight_{weight:g}".replace(".", "p")
        result["control_effort_weight"] = weight
        result["solution"] = str(case / "solution.csv")
        records.append(result)
    summary = output_dir / "apollo11_trade_study.json"
    summary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    _plot_summary(records, output_dir / "apollo11_trade_study.png")
    best = min(
        records,
        key=lambda record: (
            record["terminal_target_residual_nd"] is None,
            record["terminal_target_residual_nd"] or float("inf"),
        ),
    )
    plot_dir = output_dir / "reference_plot"
    main(["plot-trajectory", str(seed), "--output-dir", str(plot_dir)])
    print(f"Wrote {summary}")
    print(f"Wrote {output_dir / 'apollo11_trade_study.png'}")
    print(f"Best case: {best['case']}")


def _plot_summary(records, path):
    import matplotlib.pyplot as plt

    crimson = "#9E1B32"
    charcoal = "#252525"
    weights = [record["control_effort_weight"] for record in records]
    terminal = [record["terminal_target_residual_nd"] for record in records]
    deviation = [record["max_state_delta_from_DSTE_seed_nd"] for record in records]
    control = [record["integrated_control_m_s"] for record in records]

    figure, axes = plt.subplots(1, 3, figsize=(14, 4.5), constrained_layout=True)
    for axis, values, title, color in (
        (axes[0], terminal, "Terminal residual (nd)", crimson),
        (axes[1], deviation, "Max deviation from Horizons (nd)", charcoal),
        (axes[2], control, "Integrated control (m/s)", crimson),
    ):
        axis.plot(weights, values, "o-", color=color, linewidth=2.0, markersize=6)
        axis.set_xscale("symlog", linthresh=0.01)
        axis.set_xlabel("control-effort weight")
        axis.set_title(title, color=crimson, fontweight="bold")
        axis.grid(color="#E8D5D9", linewidth=0.8)
    figure.suptitle(
        "Apollo 11 CR3BP reference: ASSET trade study",
        color=crimson,
        fontweight="bold",
    )
    figure.savefig(path, dpi=180)
    plt.close(figure)


if __name__ == "__main__":
    run_trade_study(Path("runs/apollo11_horizons/trade_study"))
