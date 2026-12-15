#!/usr/bin/env python3
"""Small file-based DSTE -> ASSET Earth-Moon CR3BP bridge."""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import math
import os
import re
import sys
from pathlib import Path

from mission_config import (
    apply_cli_defaults,
    load_mission,
    resolve_seed_path,
    validate_mission,
    write_mission,
)
from asset_mission_adapter import (
    add_reference_tracking_objective,
    apply_path_constraints,
    apply_phase_boundaries,
    configure_controlled_phase,
    link_phases,
    split_seed,
)
from mission_models import model_time_scale
from ephemeris_models import convert_eppr_trajectory_to_cr3bp
from continuation_engine import ContinuationEngine, ContinuationStage
from model_adapters import get_model_adapter
from provenance import build_manifest, write_manifest
from analysis.metrics import trajectory_metrics
from artifact_store import ArtifactStore
from trajectory_schema import (
    from_dste,
    parse_document,
    to_rows,
    validate_document,
    validate_file,
    write_document,
)


def read_dste(path: Path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    metadata = {}
    rows = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if "=" in line and not re.match(r"^[+-]?[\d.]", line):
            key, value = line.split("=", 1)
            metadata[key.strip()] = value.strip()
        elif re.match(r"^[+-]?[\d.]", line):
            values = [float(v) for v in line.replace(",", " ").split()]
            if len(values) != 7:
                raise ValueError(f"Expected 7 values in trajectory row; got {len(values)}")
            rows.append(values)

    required = ("GM1", "GM2", "lstar", "regime")
    missing = [key for key in required if key not in metadata]
    if not rows:
        raise ValueError("No trajectory state rows were found")
    if missing:
        raise ValueError(f"Missing required DSTE metadata: {', '.join(missing)}")
    times = [row[0] for row in rows]
    if not all(math.isfinite(v) for row in rows for v in row):
        raise ValueError("Trajectory contains non-finite values")
    if len(times) < 2 or not all(a < b for a, b in zip(times, times[1:])):
        raise ValueError("Trajectory time must be strictly increasing")
    if metadata["regime"].upper() != "P2;TYPE=CR3BP":
        raise ValueError(f"This example supports P2 CR3BP only; got {metadata['regime']}")
    return metadata, rows


def read_seed_csv(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = ("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd")
        if not reader.fieldnames or any(name not in reader.fieldnames for name in required):
            raise ValueError(f"Seed CSV must include columns: {', '.join(required)}")
        rows = [
            [float(row[name]) for name in required]
            for row in reader
        ]
    if len(rows) < 2 or not all(a[0] < b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Seed CSV time must be strictly increasing")
    return {}, rows


def read_seed_json(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and data.get("schema") == "dste-asset-trajectory-v1":
        model = data.get("model", {})
        formal_fields = {
            "epoch", "units", "normalization", "bodies", "dynamics"
        }
        formal = isinstance(model, dict) and formal_fields.issubset(model)
        return to_rows(validate_document(data, formal=formal))
    if isinstance(data, dict) and "trajectory" in data:
        data = data["trajectory"]
    if not isinstance(data, list):
        raise ValueError("Seed JSON must contain a trajectory list")
    rows = []
    for item in data:
        if isinstance(item, dict):
            names = ("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd")
            rows.append([float(item[name]) for name in names])
        elif isinstance(item, list) and len(item) == 7:
            rows.append([float(value) for value in item])
        else:
            raise ValueError("Each JSON seed row must contain seven values")
    if len(rows) < 2 or not all(a[0] < b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Seed JSON time must be strictly increasing")
    return {}, rows


def read_seed_yaml(path: Path):
    """Read the versioned YAML trajectory interchange document."""
    document = parse_document(path)
    model = document.get("model", {}) if isinstance(document, dict) else {}
    formal_fields = {"epoch", "units", "normalization", "bodies", "dynamics"}
    formal = isinstance(model, dict) and formal_fields.issubset(model)
    return to_rows(validate_document(document, formal=formal))


def read_seed(path: Path, mission=None):
    seed_format = (mission or {}).get("seed", {}).get("format", "")
    if seed_format in {"csv", "native_csv"} or path.suffix.lower() == ".csv":
        return read_seed_csv(path)
    if seed_format in {"yaml", "yml"} or path.suffix.lower() in {".yaml", ".yml"}:
        return read_seed_yaml(path)
    if seed_format in {"json", "native_json"} or path.suffix.lower() == ".json":
        return read_seed_json(path)
    return read_dste(path)


def seed_summary(metadata, rows):
    """Return the normalized seed values shared by inspection and refinement."""
    return {
        "metadata": metadata,
        "samples": len(rows),
        "time_start_nd": rows[0][0],
        "time_end_nd": rows[-1][0],
        "state_order": ["x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd"],
        "time_order": "increasing",
    }


def write_csv(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        columns = ["t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd"]
        if rows and len(rows[0]) == 10:
            columns.extend(("ux_nd", "uy_nd", "uz_nd"))
        writer.writerow(columns)
        writer.writerows(rows)


def inspect(args):
    metadata, rows = read_dste(args.input)
    summary = seed_summary(metadata, rows)
    print(json.dumps({
        "input": str(args.input), "type": "DSTE Integrated Trajectory File",
        **summary,
        "handoff": "valid DSTE CR3BP seed; no ASSET solve requested",
    }, indent=2))
    if args.csv:
        write_csv(args.csv, rows)
        print(f"Wrote {args.csv}")


def convert_dste_command(args):
    metadata, rows = read_dste(args.input)
    document = from_dste(
        metadata,
        rows,
        body_names={
            key: value for key, value in {
                "primary": args.primary_name,
                "secondary": args.secondary_name,
            }.items() if value
        },
    )
    write_document(args.output, document)
    print(f"Wrote trajectory interchange document: {args.output}")


def plot_trajectory_command(args):
    """Plot any supported seed, including the versioned YAML interchange."""
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("Plotting requires matplotlib") from exc

    metadata, rows = read_seed(args.input)
    if len(rows) < 2:
        raise ValueError("Trajectory must contain at least two samples")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    time = [row[0] for row in rows]
    xyz = [[row[index] for row in rows] for index in (1, 2, 3)]

    figure = plt.figure(figsize=(13, 5.5), constrained_layout=True)
    axis_3d = figure.add_subplot(1, 2, 1, projection="3d")
    axis_3d.plot(*xyz, color="#2166ac", linewidth=1.1)
    axis_3d.scatter(*[values[0] for values in xyz], color="#2ca25f", s=24)
    axis_3d.scatter(*[values[-1] for values in xyz], color="#d6604d", s=24)
    axis_3d.set_xlabel("x")
    axis_3d.set_ylabel("y")
    axis_3d.set_zlabel("z")
    axis_3d.set_title("Trajectory reader output")

    axis_xy = figure.add_subplot(1, 2, 2)
    axis_xy.plot(xyz[0], xyz[1], color="#2166ac", linewidth=1.1)
    axis_xy.scatter([xyz[0][0]], [xyz[1][0]], color="#2ca25f", s=24, label="start")
    axis_xy.scatter([xyz[0][-1]], [xyz[1][-1]], color="#d6604d", s=24, label="end")
    axis_xy.set_xlabel("x")
    axis_xy.set_ylabel("y")
    axis_xy.set_title(f"Planar projection ({len(time)} samples)")
    axis_xy.axis("equal")
    axis_xy.grid(alpha=0.25)
    axis_xy.legend()

    output = args.output_dir / "trajectory_reader_output.png"
    figure.savefig(output, dpi=180)
    plt.close(figure)
    print(json.dumps({
        "input": str(args.input),
        "output": str(output),
        "samples": len(rows),
        "metadata": metadata,
    }, indent=2))


def validate_mission_command(args):
    mission = load_mission(args.input)
    print(json.dumps({
        "mission": str(args.input),
        "schema": mission.get("schema"),
        "model": mission["model"]["type"],
        "phases": [phase["name"] for phase in mission["phases"]],
        "target": mission.get("target", {}).get("type", "none"),
        "status": "valid",
    }, indent=2))


def validate_trajectory_command(args):
    document = validate_file(args.input, formal=True)
    print(json.dumps({
        "input": str(args.input),
        "schema": document["schema"],
        "model": document["model"]["type"],
        "segments": len(document["segments"]),
        "samples": sum(len(segment["samples"]) for segment in document["segments"]),
        "status": "valid",
        "validation": ["json-schema-2020-12", "python-semantic"],
    }, indent=2))


def solve_command(args):
    mission = load_mission(args.mission)
    seed = resolve_seed_path(args.mission, mission)
    if not seed.is_file():
        raise ValueError(f"Mission seed does not exist: {seed}")
    metadata, rows = read_seed(seed, mission)
    summary = {
        "mission": str(args.mission),
        "seed": str(seed),
        "model": mission["model"]["type"],
        "phases": [phase["name"] for phase in mission["phases"]],
        "target": mission.get("target", {}).get("type", "none"),
        "seed_samples": len(rows),
        "time_span_nd": [rows[0][0], rows[-1][0]],
        "state_min_nd": [min(row[index] for row in rows) for index in range(1, 7)],
        "state_max_nd": [max(row[index] for row in rows) for index in range(1, 7)],
        "recommended_position_bound_nd": max(
            max(abs(row[index]) for row in rows) for index in range(1, 4)
        ) * 1.1,
        "dry_run": args.dry_run,
    }
    summary["position_bound_source"] = "trajectory_samples"
    if args.dry_run:
        print(json.dumps(summary, indent=2))
        return 0
    output_dir = args.output or args.mission.parent / f"{args.mission.stem}_run"
    output_dir.mkdir(parents=True, exist_ok=True)
    seed_csv = output_dir / "seed.csv"
    write_csv(seed_csv, rows)
    resolved = output_dir / "resolved_mission.json"
    resolved.write_text(json.dumps(mission, indent=2) + "\n", encoding="utf-8")
    output = output_dir / "solution.csv"
    result = main([
        "refine", str(seed), "--mission", str(args.mission),
        "--output", str(output),
    ])
    print(json.dumps({
        **summary,
        "output_directory": str(output_dir),
        "seed_csv": str(seed_csv),
        "solution": str(output),
        "report": str(output.with_suffix(".report.json")),
    }, indent=2))
    return result


def init_mission_command(args):
    templates = {
        "cr3bp": {
            "model": {"type": "earth_moon_cr3bp"},
            "target": {"type": "dste-terminal"},
        },
        "two-body": {
            "model": {
                "type": "two_body",
                "options": {"mu_km3_s2": 398600.4418, "lstar_km": 7000.0},
            },
            "target": {"type": "user-state", "options": {"state": [1, 0, 0, 0, 1, 0]}},
        },
    }
    mission = {
        "schema": "dste-asset-mission-v1",
        **templates[args.model],
        "seed": {"path": "seed.dste.txt", "format": "dste"},
        "phases": [{"name": "main", "segments": 50}],
        "constraints": {"position_bound_nd": 2.0},
        "objective": {"terms": [{"type": "control_effort", "weight": 1.0}]},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_mission(args.output, mission)
    print(f"Wrote mission template: {args.output}")
    return 0


def init_from_dste_command(args):
    metadata, rows = read_dste(args.input)
    mission = {
        "schema": "dste-asset-mission-v1",
        "seed": {"path": str(args.input.resolve()), "format": "dste"},
        "model": {
            "type": "earth_moon_cr3bp",
            "state": ["x", "y", "z", "vx", "vy", "vz"],
            "controls": ["ux", "uy", "uz"],
        },
        "phases": [{
            "name": "transfer",
            "segments": args.segments,
            "transcription": args.transcription,
            "control_mode": "HighestOrderSpline",
        }],
        "target": {"type": "dste-terminal"},
        "constraints": {"position_bound_nd": args.position_bound},
        "objective": {"terms": [{"type": "control_effort", "weight": 1.0}]},
        "_dste_metadata": metadata,
        "_seed_summary": seed_summary(metadata, rows),
    }
    write_mission(args.output, mission)
    print(f"Wrote starter mission: {args.output}")
    return 0


def export_dste(args):
    metadata, _ = read_dste(args.template)
    with args.input.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = ("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd")
        if not reader.fieldnames or any(name not in reader.fieldnames for name in required):
            raise ValueError(f"ASSET CSV must include columns: {', '.join(required)}")
        control_cols = ("ux_nd", "uy_nd", "uz_nd")
        has_controls = all(name in reader.fieldnames for name in control_cols)
        data = []
        controls = []
        for row in reader:
            state_row = [float(row[name]) for name in required]
            if not all(math.isfinite(v) for v in state_row):
                raise ValueError("ASSET state history contains non-finite values")
            data.append(state_row)
            if has_controls:
                controls.append([float(row[name]) for name in control_cols])
    if len(data) < 2 or not all(a[0] < b[0] for a, b in zip(data, data[1:])):
        raise ValueError("ASSET time must be strictly increasing and include at least two rows")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    header = [
        "DSTE Integrated Trajectory File",
        f"GM1 = {metadata['GM1']}",
        f"GM2 = {metadata['GM2']}",
        f"lstar = {metadata['lstar']}",
        f"rP2 = {metadata['rP2']}",
        f"JC = {metadata['JC']}",
        f"regime={metadata['regime']}",
    ]
    lines = header + [" ".join(f"{v:.16E}" for v in row) for row in data]
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")

    sidecar = None
    if has_controls:
        sidecar = args.output.with_suffix(".controls.csv")
        with sidecar.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(("t_nd", *control_cols))
            writer.writerows([[row[0], *u] for row, u in zip(data, controls)])

    manifest = {
        "asset_input": str(args.input), "dste_visualization_file": str(args.output),
        "samples": len(data), "regime": metadata["regime"],
        "controls_in_asset_input": has_controls,
        "controls_sidecar": str(sidecar) if sidecar else None,
        "jacobi_header": "copied from template; powered trajectory Jacobi constant may vary",
        "note": "DSTE visualization file contains state history only; control history remains in the companion CSV.",
    }
    manifest_path = args.output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def read_asset_csv(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = ("t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd")
        if not reader.fieldnames or any(name not in reader.fieldnames for name in required):
            raise ValueError(f"ASSET CSV must include columns: {', '.join(required)}")
        rows = []
        for source_row in reader:
            row = [float(source_row[name]) for name in reader.fieldnames]
            if not all(math.isfinite(value) for value in row):
                raise ValueError("ASSET CSV contains non-finite values")
            rows.append(row)
    if len(rows) < 2 or not all(a[0] < b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("ASSET time must be strictly increasing and include at least two rows")
    return reader.fieldnames, rows


def observed_position_bound_from_rows(rows):
    """Calculate the observed position envelope directly from trajectory samples."""
    if not rows:
        raise ValueError("Cannot calculate a position envelope from an empty trajectory")
    bound = max(abs(row[index]) for row in rows for index in (1, 2, 3))
    if not math.isfinite(bound) or bound <= 0:
        raise ValueError("Trajectory observed position bound must be positive")
    return bound


def resample_asset_history(columns, rows, samples):
    """Densify ASSET nodes for smoother visualization/export.

    The original collocation nodes remain the authoritative solution. State
    values use a cubic interpolant when SciPy is available; controls use
    piecewise-linear interpolation so the visualization does not invent
    high-frequency actuator behavior.
    """
    if samples <= len(rows):
        return rows
    import numpy as np
    from scipy.interpolate import CubicSpline

    source_time = np.asarray([row[0] for row in rows], dtype=float)
    dense_time = np.linspace(source_time[0], source_time[-1], samples)
    dense = [dense_time.tolist()]
    state_indices = range(1, min(7, len(rows[0])))
    for index in state_indices:
        values = np.asarray([row[index] for row in rows], dtype=float)
        dense.append(CubicSpline(source_time, values)(dense_time).tolist())
    for index in range(7, len(rows[0])):
        values = np.asarray([row[index] for row in rows], dtype=float)
        dense.append(np.interp(dense_time, source_time, values).tolist())
    return [
        [dense[column][row_index] for column in range(len(dense))]
        for row_index in range(samples)
    ]


def plot_comparison(args):
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("Plotting requires matplotlib") from exc

    mission = load_mission(args.mission) if args.mission else None
    dste_metadata, dste_rows = read_seed(args.dste, mission)
    frame_label = "DSTE seed"
    ephemeris_plot = bool(
        mission and mission.get("model", {}).get("type") in {"eppr", "nbody"}
    )
    if ephemeris_plot:
        model_seed = args.asset.parent / "seed_model_frame.csv"
        if not model_seed.is_file():
            raise ValueError(
                f"Missing model-frame seed for ephemeris plot: {model_seed}"
            )
        _, dste_rows = read_asset_csv(model_seed)
        frame_label = "DSTE seed (model frame)"
    asset_columns, asset_rows = read_asset_csv(args.asset)
    plotted_asset_rows = asset_rows
    if args.smooth_samples > len(asset_rows):
        try:
            plotted_asset_rows = resample_asset_history(
                asset_columns, asset_rows, args.smooth_samples
            )
        except ImportError:
            print("SciPy unavailable; plotting raw ASSET nodes", file=sys.stderr)
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    dste_time = [row[0] for row in dste_rows]
    dste_xyz = [[row[index] for row in dste_rows] for index in (1, 2, 3)]
    asset_time = [row[0] for row in plotted_asset_rows]
    asset_xyz = [[row[index] for row in plotted_asset_rows] for index in (1, 2, 3)]

    fig = plt.figure(figsize=(13, 5.5), constrained_layout=True)
    ax3d = fig.add_subplot(1, 2, 1, projection="3d")
    ax3d.plot(*dste_xyz, color="#2166ac", linewidth=1.0, label=frame_label)
    ax3d.plot(*asset_xyz, color="#d6604d", linewidth=2.0, label="ASSET refined")
    ax3d.scatter(*[values[0] for values in dste_xyz], color="#2166ac", s=18)
    ax3d.scatter(*[values[-1] for values in asset_xyz], color="#d6604d", s=24)
    ax3d.set_xlabel("x (nd)")
    ax3d.set_ylabel("y (nd)")
    ax3d.set_zlabel("z (nd)")
    ax3d.set_title("Rotating-frame trajectory")
    ax3d.legend()

    axxy = fig.add_subplot(1, 2, 2)
    axxy.plot(dste_xyz[0], dste_xyz[1], color="#2166ac", linewidth=1.0, label=frame_label)
    axxy.plot(asset_xyz[0], asset_xyz[1], color="#d6604d", linewidth=2.0, label="ASSET refined")
    axxy.set_xlabel("x (nd)")
    axxy.set_ylabel("y (nd)")
    axxy.set_title("Planar projection")
    axxy.grid(alpha=0.25)
    axxy.axis("equal")
    axxy.legend()
    ax3d.set_title("Ephemeris-frame trajectory" if ephemeris_plot else "Rotating-frame trajectory")
    fig.savefig(output_dir / "trajectory_comparison.png", dpi=180)
    plt.close(fig)

    if not ephemeris_plot:
        model = (mission or {}).get("model", {})
        bodies = model.get("bodies", {})
        gm1 = dste_metadata.get("GM1")
        gm2 = dste_metadata.get("GM2")
        r_p2 = dste_metadata.get("rP2")
        if gm1 is None:
            gm1 = bodies.get("primary", {}).get("mu_km3_s2")
        if gm2 is None:
            gm2 = bodies.get("secondary", {}).get("mu_km3_s2")
        source_metadata = dste_metadata.get("source_metadata", {})
        if r_p2 is None:
            r_p2 = source_metadata.get("rP2")
        if gm1 is None or gm2 is None or r_p2 is None:
            raise ValueError(
                "Comparison plot requires GM1, GM2, and rP2 metadata "
                "from a DSTE or versioned trajectory input"
            )
        gm1 = float(str(gm1).split()[0])
        gm2 = float(str(gm2).split()[0])
        moon_x = 1.0 - gm2 / (gm1 + gm2)
        moon_radius = float(str(r_p2).split()[0])
        zoom_half_width = max(0.08, 20.0 * moon_radius)
        fig, axis = plt.subplots(figsize=(7, 7), constrained_layout=True)
        axis.plot(dste_xyz[0], dste_xyz[1], color="#2166ac", linewidth=1.0, label=frame_label)
        axis.plot(asset_xyz[0], asset_xyz[1], color="#d6604d", linewidth=2.0, label="ASSET refined")
        axis.scatter([moon_x], [0.0], color="#555555", s=70, marker="o", label="Secondary body")
        axis.set_xlim(moon_x - zoom_half_width, moon_x + zoom_half_width)
        axis.set_ylim(-zoom_half_width, zoom_half_width)
        axis.set_aspect("equal")
        axis.set_xlabel("x (nd)")
        axis.set_ylabel("y (nd)")
        axis.set_title("Secondary-body vicinity")
        axis.grid(alpha=0.25)
        axis.legend()
        fig.savefig(output_dir / "secondary_body_zoom.png", dpi=180)
        plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, constrained_layout=True)
    labels = ("x", "y", "z")
    for index, (axis, label) in enumerate(zip(axes, labels)):
        axis.plot(dste_time, dste_xyz[index], color="#2166ac", linewidth=1.0, label=frame_label)
        axis.plot(asset_time, asset_xyz[index], color="#d6604d", linewidth=2.0, label="ASSET refined")
        axis.set_ylabel(f"{label} (nd)")
        axis.grid(alpha=0.25)
    axes[0].legend()
    axes[-1].set_xlabel("time (nd)")
    fig.suptitle("Position history comparison")
    fig.savefig(output_dir / "state_comparison.png", dpi=180)
    plt.close(fig)

    outputs = [
        "trajectory_comparison.png",
        "state_comparison.png",
    ]
    if not ephemeris_plot:
        outputs.insert(1, "secondary_body_zoom.png")
    controls = ("ux_nd", "uy_nd", "uz_nd")
    if all(name in asset_columns for name in controls):
        fig, axis = plt.subplots(figsize=(11, 4.5), constrained_layout=True)
        for index, name in enumerate(controls, start=7):
            axis.plot(asset_time, [row[index] for row in plotted_asset_rows], label=name)
        axis.set_xlabel("time (nd)")
        axis.set_ylabel("control acceleration (nd)")
        axis.set_title("ASSET control history")
        axis.grid(alpha=0.25)
        axis.legend()
        fig.savefig(output_dir / "asset_controls.png", dpi=180)
        plt.close(fig)
        outputs.append("asset_controls.png")

    if args.smooth_csv and plotted_asset_rows is not asset_rows:
        write_csv(args.smooth_csv, plotted_asset_rows)
        outputs.append(str(args.smooth_csv))

    print(json.dumps({
        "dste": str(args.dste),
        "asset": str(args.asset),
        "outputs": [str(output_dir / name) for name in outputs],
    }, indent=2))


def optimize(args):
    mission = load_mission(args.mission) if args.mission else None
    metadata, rows = read_seed(args.input, mission)
    observed_position_bound = observed_position_bound_from_rows(rows)

    # Support an isolated Windows --target install stored next to this script.
    runtime = Path(__file__).resolve().parent / "asset_asrl_runtime"
    if runtime.is_dir():
        sys.path.insert(0, str(runtime))
        if os.name == "nt":
            for dll_dir in (runtime, runtime / "Library" / "bin"):
                if dll_dir.is_dir():
                    os.add_dll_directory(str(dll_dir))
    elif os.name == "nt":
        # The PyPI wheel depends on cspice.dll and LLVM's libc++/libunwind.
        # Python 3.8+ does not reliably search PATH for extension DLL
        # dependencies, so register the common runtime locations explicitly.
        dll_dirs = [
            Path(sys.prefix) / "Library" / "bin",
            Path(sys.prefix) / "Lib" / "site-packages" / "spiceypy" / "utils",
        ]
        dll_dirs.extend(Path(entry) for entry in os.environ.get("PATH", "").split(os.pathsep))
        for dll_dir in dll_dirs:
            if dll_dir.is_dir():
                os.add_dll_directory(str(dll_dir))
    try:
        import asset_asrl as ast
        from asset_asrl.Astro.AstroModels import CR3BP
    except ImportError as exc:
        raise RuntimeError(
            f"Could not import ASSET ({exc}). Install the official asset-asrl "
            "package and its Windows runtime dependencies, then rerun this command."
        ) from exc

    model = mission["model"] if mission else {"type": "earth_moon_cr3bp"}
    model_adapter = get_model_adapter(model["type"])
    if mission and model_adapter.is_ephemeris:
        options = model.setdefault("options", {})
        options["spice_kernels"] = [
            str((args.mission.parent / kernel).resolve())
            if not Path(kernel).is_absolute() else str(Path(kernel))
            for kernel in options.get("spice_kernels", [])
        ]
    vf = ast.VectorFunctions
    oc = ast.OptimalControl
    normalization = model_adapter.normalization(metadata, model)
    gm1 = normalization["gm1"]
    gm2 = normalization["gm2"]
    lstar = normalization["lstar"]
    mu = normalization["mu"]
    ephemeris_model = model_adapter.is_ephemeris
    if model_adapter.name != "earth_moon_cr3bp":
        ode, model_lstar, tstar, ephemeris_frame = model_adapter.build_ode(
            ast, model, metadata=metadata,
            perturbation_scale=getattr(args, "perturbation_scale", 1.0),
        )
    else:
        ode = model_adapter.build_controlled_ode(
            ast, model, metadata=metadata
        ) if args.target in (
            "lunar-circular-orbit", "dste-terminal", "user-state",
            "circular-orbit",
        ) else CR3BP(gm1, gm2, lstar)
        model_lstar, tstar = lstar, normalization["tstar"]

    rows_for_model = rows
    if ephemeris_model:
        rows_for_model = model_adapter.prepare_seed(
            rows, model, model.get("seed_frame", "cr3bp"), ephemeris_frame
        )
    target_state = None
    if args.target == "user-state":
        if not mission:
            raise ValueError("user-state target requires --mission")
        target_state = [
            float(value) for value in mission["target"]["options"]["state"]
        ]
    if args.target in ("lunar-circular-orbit", "dste-terminal", "user-state", "circular-orbit"):
        if model["type"] == "earth_moon_cr3bp":
            ode = model_adapter.build_controlled_ode(
                ast, model, metadata=metadata
            )
        if target_state is None:
            target_options = (
                mission.get("target", {}).get("options", {})
                if mission else {}
            )
            target_state = model_adapter.resolve_target_state(
                args.target,
                rows_for_model,
                metadata,
                radius_nd=target_options.get("radius_nd"),
                angle_rad=target_options.get("angle_rad", 0.0),
                orbit_altitude_km=args.orbit_altitude_km,
            )
    else:
        ode = CR3BP(gm1, gm2, lstar)

    # ASSET phase inputs are [six states, time, controls, ODE parameters].
    # Keeping the original DSTE time values here is important: it fixes the
    # duration of the handoff and lets ASSET interpolate the seed onto its mesh.
    guess = [[*row[1:], row[0]] + ([0.0, 0.0, 0.0] if target_state is not None else []) for row in rows_for_model]
    seed_guess = guess
    solver_status = {"converged": True, "flags": []}

    def solve_phase(position_bound=None, phase_guess=None, phase_target=None):
        active_guess = phase_guess if phase_guess is not None else guess
        active_target = phase_target if phase_target is not None else target_state
        phase = ode.phase(args.transcription)
        phase.setTraj(active_guess, args.segments)
        if args.control_mode:
            phase.setControlMode(args.control_mode)
        if args.adaptive_mesh:
            phase.setAdaptiveMesh(True)
        phase.addBoundaryValue("Front", list(range(6)), active_guess[0][:6])
        phase.addBoundaryValue("Front", [6], [active_guess[0][6]])
        if args.free_final_time and active_target is not None:
            phase.addLUVarBound(
                "Back", 6, active_guess[0][6] + args.min_time_scale * active_guess[-1][6],
                active_guess[0][6] + args.max_time_scale * active_guess[-1][6]
            )
        else:
            phase.addBoundaryValue("Back", [6], [active_guess[-1][6]])
        phase.optimizer.EContol = args.tolerance
        if active_target is None:
            flag = phase.solve()
        else:
            phase.addBoundaryValue("Back", list(range(6)), active_target)
            umax_nd = args.max_accel_m_s2 * tstar * tstar / model_lstar
            configure_controlled_phase(phase, position_bound, umax_nd)
            u = vf.Arguments(3)
            phase.addIntegralObjective(
                args.control_effort_weight * (u[0] ** 2 + u[1] ** 2 + u[2] ** 2),
                [7, 8, 9],
            )
            if args.time_objective_weight:
                phase.addDeltaTimeObjective(args.time_objective_weight)
            if args.fuel_objective_weight:
                phase.addIntegralObjective(
                    args.fuel_objective_weight * vf.sqrt(u.squared_norm() + 1.0e-12),
                    [7, 8, 9]
                )
            if args.seed_tracking_weight > 0:
                add_reference_tracking_objective(
                    phase,
                    active_guess,
                    vf.Arguments,
                    args.seed_tracking_weight,
                )
            if mission:
                apply_path_constraints(phase, mission["constraints"])
            phase.optimizer.set_PrintLevel(0)
            flag = phase.optimize()
        solver_status["flags"].append(str(flag))
        solver_status["converged"] = (
            solver_status["converged"]
            and flag == ast.Solvers.ConvergenceFlags.CONVERGED
        )
        return phase.returnTraj()

    def solve_multiphase(position_bound):
        """Solve mission phases linked at their state/time boundaries."""
        mission = load_mission(args.mission)
        phase_defs = mission["phases"]
        phase_count = len(phase_defs)
        chunks = split_seed(guess, phase_defs)

        phases = []
        for phase_index, (phase_def, phase_guess) in enumerate(zip(phase_defs, chunks)):
            phase = ode.phase(args.transcription)
            phase.setTraj(phase_guess, int(phase_def.get("segments", args.segments)))
            if args.control_mode:
                phase.setControlMode(args.control_mode)
            if args.adaptive_mesh:
                phase.setAdaptiveMesh(True)
            if phase_index == 0 and "initial_state" not in phase_def:
                phase.addBoundaryValue("Front", list(range(6)), phase_guess[0][:6])
                phase.addBoundaryValue("Front", [6], [phase_guess[0][6]])
            phase.addBoundaryValue("Back", [6], [phase_guess[-1][6]])
            if phase_index == phase_count - 1 and "final_state" not in phase_def:
                phase.addBoundaryValue("Back", list(range(6)), target_state)
            apply_phase_boundaries(
                phase,
                phase_def,
                front_state=phase_guess[0][:6] if phase_index == 0 else None,
                back_state=target_state if phase_index == phase_count - 1 else None,
            )
            umax_nd = args.max_accel_m_s2 * tstar * tstar / model_lstar
            configure_controlled_phase(phase, position_bound, umax_nd)
            apply_path_constraints(phase, mission["constraints"])
            u = vf.Arguments(3)
            phase.addIntegralObjective(
                args.control_effort_weight * (u[0] ** 2 + u[1] ** 2 + u[2] ** 2),
                [7, 8, 9],
            )
            if args.time_objective_weight:
                phase.addDeltaTimeObjective(args.time_objective_weight)
            if args.fuel_objective_weight:
                phase.addIntegralObjective(
                    args.fuel_objective_weight * vf.sqrt(u.squared_norm() + 1.0e-12),
                    [7, 8, 9]
                )
            if args.seed_tracking_weight > 0:
                add_reference_tracking_objective(
                    phase,
                    phase_guess,
                    vf.Arguments,
                    args.seed_tracking_weight,
                )
            phase.optimizer.set_PrintLevel(0)
            phases.append(phase)

        problem = oc.OptimalControlProblem()
        for phase in phases:
            problem.addPhase(phase)
        link_phases(problem, phases)
        if args.adaptive_mesh:
            problem.setAdaptiveMesh(True, True)
        problem.optimizer.set_PrintLevel(0)
        flag = problem.optimize()
        solver_status["flags"].append(str(flag))
        solver_status["converged"] = (
            solver_status["converged"]
            and flag == ast.Solvers.ConvergenceFlags.CONVERGED
        )

        combined = []
        for index, phase in enumerate(phases):
            trajectory = phase.returnTraj()
            combined.extend(trajectory if index == 0 else trajectory[1:])
        return combined

    initial_position_bound = observed_position_bound or args.max_position_nd
    bounds = [initial_position_bound]
    if target_state is not None and observed_position_bound is None:
        while bounds[-1] < args.max_position_nd_max:
            bounds.append(min(args.max_position_nd_max, bounds[-1] * 2.0))
    solution = None
    position_bound_used = bounds[-1]
    stage_targets = [target_state]
    dynamics_scales = list(getattr(args, "dynamics_scales", [1.0]))
    if (
        not ephemeris_model
        and dynamics_scales != [1.0]
        and model["type"] != "earth_moon_cr3bp"
    ):
        raise ValueError(
            "pure continuation is supported for earth_moon_cr3bp, eppr, and nbody"
        )
    if ephemeris_model or dynamics_scales != [1.0]:
        stage_targets = [target_state] * len(dynamics_scales)
    if args.target == "lunar-circular-orbit" and args.stages > 1:
        start = rows[-1][1:]
        stage_targets = [
            [start[i] + (target_state[i] - start[i]) * stage / args.stages for i in range(6)]
            for stage in range(1, args.stages + 1)
        ]
    stage_guess = guess
    artifacts = ArtifactStore(args.output.parent)
    multiphase = bool(args.mission and len(load_mission(args.mission)["phases"]) > 1)
    def trajectory_csv_rows(trajectory):
        return [
            [point[6], *point[:6], *point[7:10]]
            if target_state is not None else [point[6], *point[:6]]
            for point in trajectory
        ]

    def solve_continuation_stage(stage_index, stage_target, stage_scale, guess):
        if ephemeris_model:
            args.perturbation_scale = stage_scale
            ode, model_lstar, tstar, ephemeris_frame = model_adapter.build_ode(
                ast, model, metadata=metadata,
                perturbation_scale=stage_scale,
            )
        stage_solution = None
        for position_bound in bounds:
            if multiphase and stage_index == len(stage_targets) - 1:
                stage_solution = solve_multiphase(position_bound)
            else:
                stage_solution = solve_phase(position_bound, guess, stage_target)
            if not stage_solution:
                raise RuntimeError("ASSET returned an empty trajectory")
            terminal_residual = (
                max(abs(stage_solution[-1][i] - stage_target[i]) for i in range(6))
                if stage_target is not None else 0.0
            )
            position_bound_used = position_bound
            if terminal_residual <= max(args.tolerance * 10.0, 1.0e-8):
                break
        return stage_solution, terminal_residual

    stage_cursor = 0

    def solve_stage(stage_scale, guess):
        nonlocal stage_cursor
        stage_index = stage_cursor
        stage_cursor += 1
        stage_solution, terminal_residual = solve_continuation_stage(
            stage_index,
            stage_targets[stage_index],
            stage_scale,
            guess,
        )
        return ContinuationStage(
            parameter=stage_scale,
            solution=stage_solution,
            terminal_residual=terminal_residual,
            converged=terminal_residual <= max(args.tolerance * 10.0, 1.0e-8),
            metadata={"stage_index": stage_index},
        )

    def persist_stage(stage):
        stage_solution = stage.solution
        stage_scale = stage.parameter
        if dynamics_scales != [1.0]:
            stage_path = artifacts.continuation_stage(stage_scale)
            write_csv(stage_path, trajectory_csv_rows(stage_solution))
            if model["type"] == "eppr" and model.get("optimization_frame") != "cr3bp":
                original_rows = convert_eppr_trajectory_to_cr3bp(
                    ephemeris_frame,
                    [[point[6], *point[:6]] for point in stage_solution],
                )
                write_csv(
                    args.output.parent
                    / f"continuation_scale_{stage_scale:g}_cr3bp.csv",
                    original_rows,
                )
    continuation_results = []
    continuation = load_mission(args.mission).get("continuation", {}) if args.mission else {}
    dynamics_config = continuation.get("dynamics", {})
    continuation_results = ContinuationEngine(
        dynamics_scales,
        on_failure=dynamics_config.get("on_failure", "stop"),
        min_step=float(dynamics_config.get("min_step", 1.0e-3)),
        max_retries=int(dynamics_config.get("max_retries", 8)),
    ).run(stage_guess, solve_stage, persist_stage=persist_stage)
    if continuation_results:
        solution = continuation_results[-1].solution
        stage_guess = solution
    if not solution:
        raise RuntimeError("ASSET returned an empty trajectory")
    has_controls = target_state is not None
    out_rows = trajectory_csv_rows(solution)
    write_csv(args.output, out_rows)
    if ephemeris_model:
        write_csv(args.output.parent / "seed_model_frame.csv", [
            [row[0], *row[1:7]] for row in rows_for_model
        ])
    terminal_delta = [solution[-1][i] - seed_guess[-1][i] for i in range(6)]
    metrics = trajectory_metrics(solution, rows_for_model, lstar, tstar)
    max_path_delta = metrics["max_state_delta_from_DSTE_seed_nd"]
    rms_seed_delta = metrics["rms_state_delta_from_DSTE_seed_nd"]
    integrated_control_m_s = metrics["integrated_control_m_s"]
    max_control_nd = max((abs(value) for point in solution for value in point[7:10]), default=0.0) if has_controls else None
    max_control_m_s2 = max_control_nd * lstar / (tstar * tstar) if has_controls else None
    terminal_residual = max(abs(solution[-1][i] - target_state[i]) for i in range(6)) if has_controls else None
    converged = (
        terminal_residual <= max(args.tolerance * 10.0, 1.0e-8)
        and solver_status["converged"]
        if has_controls else solver_status["converged"]
    )
    max_abs_position = float(max(
        abs(point[index]) for point in solution for index in range(3)
    ))
    position_bound_active = bool(
        has_controls
        and max_abs_position >= position_bound_used - max(args.tolerance * 10.0, 1.0e-8)
    )
    report = {
        "input": str(args.input), "output": str(args.output),
        "model": model,
        "model_adapter": model_adapter.diagnostics(model),
        "dynamics_scales": dynamics_scales if ephemeris_model else [1.0],
        "target": args.target,
        "target_altitude_km": args.orbit_altitude_km if has_controls and args.target == "lunar-circular-orbit" else None,
        "free_final_time": args.free_final_time if has_controls else False,
        "final_time_nd": solution[-1][6],
        "target_state_nd": target_state,
        "mission_specification": str(args.mission) if args.mission else None,
        "objective": {
            "control_effort_weight": args.control_effort_weight,
            "seed_deviation_weight": args.seed_tracking_weight,
        },
        "transcription": args.transcription,
        "control_mode": args.control_mode,
        "adaptive_mesh": args.adaptive_mesh,
        "method": (
            f"ASSET {args.transcription} phase with bounded position, "
            "bounded acceleration controls, reference tracking, and squared-control effort objective"
            if has_controls else
            f"ASSET {args.transcription} ballistic phase; fixed DSTE initial state "
            "and endpoint times; terminal state free"
        ),
        "segments": args.segments, "stages": args.stages if has_controls else 0, "output_samples": len(out_rows),
        "status": "terminal_target_met" if converged and has_controls else "terminal_target_missed" if has_controls else "ballistic_phase_solved",
        "result_classification": (
            "CONVERGED_VALID" if converged and has_controls
            else "CONVERGED_FEASIBILITY" if converged
            else "TARGET_REACHED_BUT_SOLVER_FAILED" if has_controls and terminal_residual <= 1e-6
            else "DIVERGED"
        ),
        "solver_converged": solver_status["converged"],
        "solver_flags": solver_status["flags"],
        **metrics,
        "rms_state_delta_from_DSTE_seed_nd": rms_seed_delta,
        "max_terminal_state_delta_from_DSTE_seed_nd": max(abs(v) for v in terminal_delta),
        "terminal_target_residual_nd": terminal_residual,
        "control_bound_m_s2": args.max_accel_m_s2 if has_controls else None,
        "position_bound_abs_nd": position_bound_used if has_controls else None,
        "position_bound_initial_nd": initial_position_bound if has_controls else None,
        "position_bound_source": (
            "trajectory_samples" if has_controls else "not_applicable"
        ),
        "position_bound_auto_relaxed": position_bound_used > initial_position_bound if has_controls else False,
        "position_bound_attempts_nd": bounds if has_controls else None,
        "max_abs_position_nd": max_abs_position,
        "position_bound_active": position_bound_active,
        "quality_warning": (
            "solution reaches the position bound; review path constraints and mission geometry"
            if position_bound_active else None
        ),
        "max_control_component_m_s2": max_control_m_s2,
        "integrated_control_m_s": integrated_control_m_s if has_controls else None,
        "scope": (
            "powered DSTE-terminal matching with bounded position and quadratic control-effort objective"
            if has_controls and args.target == "dste-terminal"
            else "powered user-defined terminal-state optimization with bounded position and quadratic control-effort objective"
            if has_controls and args.target == "user-state"
            else "powered circular-lunar-orbit targeting with bounded position and quadratic control-effort objective"
            if has_controls
            else "ballistic CR3BP feasibility transcription; no mission objective or controls"
        ),
    }
    report_path = artifacts.report
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    mission_path = Path(args.mission).resolve() if args.mission else None
    mission_spec = load_mission(mission_path) if mission_path else None
    write_manifest(
        artifacts.manifest,
        build_manifest(
            output_dir=args.output.parent,
            mission=mission_spec,
            mission_path=mission_path,
            report=report,
            seed_path=Path(args.input),
        ),
    )
    print(json.dumps(report, indent=2))
    return 0 if converged else 3


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dste-asset", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_inspect = sub.add_parser("inspect", help="validate a DSTE file and show its metadata")
    p_inspect.add_argument("input", type=Path)
    p_inspect.add_argument("--csv", type=Path, help="also export a plain CSV")
    p_inspect.set_defaults(func=inspect)
    p_convert = sub.add_parser(
        "convert-dste",
        help="convert available DSTE trajectory metadata to versioned YAML/JSON",
    )
    p_convert.add_argument("input", type=Path)
    p_convert.add_argument("--output", type=Path, required=True)
    p_convert.add_argument("--primary-name")
    p_convert.add_argument("--secondary-name")
    p_convert.set_defaults(func=convert_dste_command)
    p_plot_trajectory = sub.add_parser(
        "plot-trajectory",
        help="plot any supported trajectory seed, including YAML interchange",
    )
    p_plot_trajectory.add_argument("input", type=Path)
    p_plot_trajectory.add_argument("--output-dir", type=Path, default=Path("plots"))
    p_plot_trajectory.set_defaults(func=plot_trajectory_command)
    p_mission = sub.add_parser(
        "validate-mission", help="validate a generic mission specification"
    )
    p_mission.add_argument("input", type=Path)
    p_mission.set_defaults(func=validate_mission_command)
    p_trajectory = sub.add_parser(
        "validate-trajectory",
        help="validate a JSON/YAML trajectory with the formal schema",
    )
    p_trajectory.add_argument("input", type=Path)
    p_trajectory.set_defaults(func=validate_trajectory_command)
    p_solve = sub.add_parser(
        "solve", help="solve a mission JSON using its configured seed path"
    )
    p_solve.add_argument("mission", type=Path)
    p_solve.add_argument("--dry-run", action="store_true",
                         help="validate the seed and print the resolved formulation")
    p_solve.add_argument("--output", type=Path,
                         help="run directory (default: <mission>_run)")
    p_solve.set_defaults(func=solve_command)
    p_init = sub.add_parser("init-mission", help="write a starter mission JSON")
    p_init.add_argument("--model", choices=("cr3bp", "two-body"), default="cr3bp")
    p_init.add_argument("--output", type=Path, default=Path("mission.json"))
    p_init.set_defaults(func=init_mission_command)
    p_from_dste = sub.add_parser(
        "init-from-dste", help="create a starter mission from a DSTE export"
    )
    p_from_dste.add_argument("input", type=Path)
    p_from_dste.add_argument("--output", type=Path, default=Path("mission_from_dste.json"))
    p_from_dste.add_argument("--segments", type=int, default=100)
    p_from_dste.add_argument("--transcription", choices=("LGL3", "LGL5", "LGL7"), default="LGL7")
    p_from_dste.add_argument("--position-bound", type=float, default=2.0)
    p_from_dste.set_defaults(func=init_from_dste_command)
    p_export = sub.add_parser("export-dste", help="write an ASSET state history in DSTE's integrated-trajectory format")
    p_export.add_argument("input", type=Path, help="ASSET CSV solution")
    p_export.add_argument("--template", type=Path, required=True, help="DSTE trajectory file supplying system metadata")
    p_export.add_argument("--output", type=Path, default=Path("asset_solution.dste.txt"))
    p_export.set_defaults(func=export_dste)
    p_plot = sub.add_parser("plot", help="plot a DSTE seed against an ASSET CSV")
    p_plot.add_argument("dste", type=Path, help="DSTE integrated trajectory file")
    p_plot.add_argument("asset", type=Path, help="ASSET solution CSV")
    p_plot.add_argument(
        "--mission", type=Path,
        help="mission YAML/JSON; enables model-frame reference plotting for EPPR/N-body",
    )
    p_plot.add_argument("--output-dir", type=Path, default=Path("plots"))
    p_plot.add_argument(
        "--smooth-samples", type=int, default=1000,
        help="dense samples for smooth state plots (0 disables resampling)",
    )
    p_plot.add_argument(
        "--smooth-csv", type=Path,
        help="also write the densified visualization history as ASSET CSV",
    )
    p_plot.set_defaults(func=plot_comparison)
    p_opt = sub.add_parser("refine", aliases=["optimize"], help="solve a ballistic CR3BP phase with ASSET")
    p_opt.add_argument("input", type=Path)
    p_opt.add_argument(
        "--mission", type=Path,
        help="generic mission JSON; mission settings override solver defaults",
    )
    p_opt.add_argument("--output", type=Path, default=Path("asset_refined.csv"))
    p_opt.add_argument("--segments", type=int, default=250)
    p_opt.add_argument(
        "--transcription", choices=("LGL3", "LGL5", "LGL7"),
        default="LGL5",
        help="ASSET collocation transcription; LGL7 gives higher-order arcs",
    )
    p_opt.add_argument(
        "--control-mode",
        choices=("FirstOrderSpline", "HighestOrderSpline", "BlockConstant"),
        default="HighestOrderSpline",
        help="control interpolation used by ASSET",
    )
    p_opt.add_argument(
        "--adaptive-mesh", action="store_true",
        help="enable ASSET hp-adaptive mesh refinement",
    )
    p_opt.add_argument("--tolerance", type=float, default=1e-10)
    p_opt.add_argument(
        "--target",
        choices=("none", "dste-terminal", "lunar-circular-orbit", "user-state", "circular-orbit"),
        default="none",
        help="none, match the DSTE endpoint, or target a circular lunar orbit",
    )
    p_opt.add_argument(
        "--stages", type=int, default=5,
        help="continuation stages from the DSTE endpoint to the lunar target (default: 5)",
    )
    p_opt.add_argument("--orbit-altitude-km", type=float, default=100.0)
    p_opt.add_argument("--max-accel-m-s2", type=float, default=1.0e-2)
    p_opt.add_argument("--control-effort-weight", type=float, default=1.0)
    p_opt.add_argument("--seed-tracking-weight", type=float, default=0.0)
    p_opt.add_argument("--time-objective-weight", type=float, default=0.0)
    p_opt.add_argument("--fuel-objective-weight", type=float, default=0.0)
    p_opt.add_argument(
        "--perturbation-scale",
        type=float,
        default=1.0,
        help="single EPPR/N-body perturbation scale when no mission schedule is used",
    )
    p_opt.add_argument(
        "--free-final-time", action="store_true",
        help="allow powered ASSET solves to vary final time within configured scales",
    )
    p_opt.add_argument("--min-time-scale", type=float, default=0.8)
    p_opt.add_argument("--max-time-scale", type=float, default=1.5)
    p_opt.add_argument(
        "--max-position-nd",
        type=float,
        default=2.0,
        help="absolute x/y/z path bound for powered solves (default: 2.0)",
    )
    p_opt.add_argument(
        "--max-position-nd-max",
        type=float,
        default=6.0,
        help="maximum automatic relaxed position bound (default: 6.0)",
    )
    p_opt.set_defaults(func=optimize)
    args = parser.parse_args(argv)
    if getattr(args, "mission", None) and args.command in {"refine", "optimize"}:
        args = apply_cli_defaults(args, load_mission(args.mission))
    if getattr(args, "segments", 2) < 2:
        parser.error("--segments must be at least 2")
    if getattr(args, "smooth_samples", 0) < 0:
        parser.error("--smooth-samples must be non-negative")
    if getattr(args, "max_position_nd", 1.0) <= 0:
        parser.error("--max-position-nd must be positive")
    if getattr(args, "control_effort_weight", 1.0) < 0:
        parser.error("--control-effort-weight must be non-negative")
    if getattr(args, "seed_tracking_weight", 0.0) < 0:
        parser.error("--seed-tracking-weight must be non-negative")
    if getattr(args, "max_position_nd_max", 1.0) < getattr(args, "max_position_nd", 1.0):
        parser.error("--max-position-nd-max must be at least --max-position-nd")
    if getattr(args, "stages", 1) < 1:
        parser.error("--stages must be at least 1")
    if getattr(args, "min_time_scale", 1.0) <= 0 or getattr(args, "max_time_scale", 1.0) < getattr(args, "min_time_scale", 1.0):
        parser.error("time scales must be positive and max >= min")
    try:
        result = args.func(args)
        if isinstance(result, int):
            return result
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
