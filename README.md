# DSTE-ASSET Handoff

This repository connects a DSTE integrated trajectory to ASSET mission
optimization. It does not launch DSTE or create DSTE trajectories.

The normal workflow is:

1. Export an integrated trajectory from DSTE.
2. Inspect it and generate a mission.
3. Edit the mission target, constraints, and objectives.
4. Run ASSET and inspect the report.
5. Optionally export the optimized states back to DSTE format.

## DSTE handoff assumptions

The DSTE export, mission file, and ASSET solver have distinct responsibilities.
See [DSTE export requirements](docs/DSTE_EXPORT_REQUIREMENTS.md) for the
single, complete contract: what DSTE provides, what this bridge assumes, what
the mission file must define, and what ASSET does and does not validate.

## Requirements

- Python 3.10 or newer.
- The Python packages in `environment.yaml`.
- An ASSET Python installation for optimization.
- A DSTE integrated-trajectory export for DSTE-backed missions.

ASSET and DSTE are not copied into this repository. DSTE remains licensed,
desktop software; ASSET remains an external Python dependency.

```bash
python -m pip install pyyaml numpy scipy matplotlib jsonschema
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
python -m unittest discover -s tests -q
python run_mission.py --dry-run
```

On systems that enforce externally managed Python environments, create a
virtual environment first:

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

python -m pip install pyyaml numpy scipy matplotlib
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

Conda:

```bash
conda env create -f environment.yaml
conda activate asset-dste
```

## First run

The included sample is a CR3BP DSTE trajectory and mission:

```bash
python dste_asset_cli.py inspect examples/dste_lunar_transfer.dste.txt

python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_first_run \
  --dry-run
```

Remove `--dry-run` to call ASSET:

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_first_run
```

The run creates `seed.csv`, `solution.csv`, `solution.report.json`, plots,
and a DSTE export. See [Getting Started](docs/GETTING_STARTED.md) for a
line-by-line walkthrough.

## Create a mission from your DSTE export

```bash
python dste_asset_cli.py init-from-dste \
  path/to/trajectory.dste.txt \
  --output mission_from_dste.yaml

python dste_asset_cli.py validate-mission mission_from_dste.yaml

python run_mission.py \
  --mission mission_from_dste.yaml \
  --output runs/mission_001
```

`init-from-dste` writes the DSTE path as an absolute seed path and adds a
single target state from the final seed state. Edit the generated mission
before solving to set the intended terminal state, phase, constraints, and
objective. Mission files may be JSON or YAML; YAML requires PyYAML.

## Main entry points

| Entry point | Use |
|---|---|
| `run_mission.py` | Recommended mission runner for CLI or Spyder |
| `dste_asset_cli.py` | Inspection, mission validation, plotting, export, and advanced CR3BP refinement |
| `asset_api.py` | Fluent Python mission builder |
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
- [DSTE-to-ASSET walkthrough](docs/dste_to_asset_guide/README.md)
- [Usage examples](docs/USAGE_EXAMPLES.md)
- [Mission schema](docs/CURRENT_SCHEMA_REQUIREMENTS.md)
- [Python API](docs/PYTHON_API.md)
- [Architecture](docs/ARCHITECTURE.md)
- [DSTE export requirements](docs/DSTE_EXPORT_REQUIREMENTS.md)
- [Segmented trajectory schema](schemas/dste-asset-trajectory-v1.schema.json)
- [Ephemeris continuation](docs/ephemeris_continuation.md)
