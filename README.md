# DSTE-ASSET Handoff

This repository connects a DSTE integrated trajectory to ASSET mission
optimization. It does not launch DSTE or create DSTE trajectories.

The normal workflow is:

1. Export an integrated trajectory from DSTE.
2. Inspect it and generate a mission.
3. Edit the mission target, constraints, and objectives.
4. Run ASSET and inspect the report.
5. Optionally export the optimized states back to DSTE format.

## Requirements

- Python 3.10 or newer.
- Install the project and its Python dependencies from the repository root
  with `python -m pip install .` (dependencies are declared in `pyproject.toml`).
- An ASSET Python installation for optimization.
- A DSTE integrated-trajectory export for DSTE-backed missions.

ASSET and DSTE are not copied into this repository. DSTE remains licensed,
desktop software; ASSET remains an external Python dependency.

For environment setup and the first dry run, follow
[Getting Started](docs/GETTING_STARTED.md). For the complete DSTE-export to
ASSET-solution workflow, use the
[DSTE-to-ASSET walkthrough](docs/DSTE_TO_ASSET.md). The checked-in sample
files and fixture-specific commands are cataloged in
[Examples](examples/README.md).

## Main entry points

| Entry point | Use |
|---|---|
| `run_mission.py` | Recommended mission runner for CLI or Spyder |
| `dste_asset_cli.py` | Inspection, mission validation, plotting, export, and advanced CR3BP refinement |
| `dste_asset` | Stable Python API for trajectories, missions, and trade studies |
| `asset_api.py` | Backward-compatible fluent Python mission builder |
| `mission_runner.py` | Library API for executing a mission |
| `examples/` | Checked-in starter mission and DSTE sample |
| `docs/` | Guides and reference documentation |
| `tools/` | Optional plotting and metadata utilities |

## Supported mission areas

The mission layer implements registered adapters for:

- `earth_moon_cr3bp`;
- `two_body`;
- `eppr`; and
- `nbody`.

CR3BP is the lowest-friction DSTE handoff. Two-body and ephemeris missions
require model-specific options and, for ephemeris models, the matching SPICE
kernels and dependencies.

The models and continuation behavior are subject to the assumptions in
[Architecture](docs/ARCHITECTURE.md). A converged numerical result is not, by
itself, a validated flight trajectory.

## Repository layout

```text
run_mission.py             CLI/Spyder mission entry point
dste_asset_cli.py          file-based bridge and utility commands
mission_config.py          mission loading and validation
model_adapters.py          model registry and adapter contract
mission_solver.py          mission orchestration
mission_runner.py          reusable mission execution API
asset_api.py               fluent Python mission builder
examples/                  checked-in seed and sample missions
docs/                      documentation
tests/                     unit and workflow tests
runs/                      generated user runs (ignored by Git)
data/spice/                bundled text kernels and kernel instructions
```

## Documentation

- [Documentation index](docs/README.md)
- [Getting Started](docs/GETTING_STARTED.md)
- [DSTE-to-ASSET walkthrough](docs/DSTE_TO_ASSET.md)
- [Usage examples](docs/USAGE_EXAMPLES.md)
- [Mission schema](docs/CURRENT_SCHEMA_REQUIREMENTS.md)
- [Python API](docs/PYTHON_API.md)
- [Architecture](docs/ARCHITECTURE.md)
- [DSTE export requirements](docs/DSTE_EXPORT_REQUIREMENTS.md)
- [Ephemeris continuation](docs/ephemeris_continuation.md)
