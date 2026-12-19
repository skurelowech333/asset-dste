# Getting Started

This walkthrough starts at a fresh checkout and ends with a dry-run check and
an optional ASSET solve.

## 1. Install dependencies

From the repository root:

```bash
python -m pip install --upgrade pip
python -m pip install .
```

ASSET is needed only to run an optimization. Install it separately:

```bash
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

Alternative Conda setup:

```bash
conda create -n asset-dste python=3.11
conda activate asset-dste
python -m pip install .
```

Then install ASSET separately if you plan to solve a mission. DSTE is not
installed by this repository.

If system Python is externally managed, use a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate             # Linux/macOS
# .\.venv\Scripts\Activate.ps1       # Windows PowerShell
python -m pip install --upgrade pip
python -m pip install .
```

Install ASSET separately in the active environment when you need to run an
optimization.

## 2. Verify the checkout

```bash
python -m unittest discover -s tests -q
python dste_asset_cli.py --help
python run_mission.py --help
python run_mission.py --dry-run
```

The unit suite can pass even when ASSET is unavailable. The first dry run
validates the mission and seed; it does not invoke ASSET.

GitHub Actions runs `python -m unittest discover -s tests -v` on pushes and
pull requests using Python 3.11 and PyYAML. It does not install ASSET; the
ASSET end-to-end integration test is skipped when its required fixture or
runtime is unavailable.

## 3. Inspect the sample

```bash
python dste_asset_cli.py inspect examples/dste_lunar_transfer.dste.txt
```

The inspection reports DSTE constants, trajectory metadata, sample count,
time range, and state envelope. It does not require ASSET.

## 4. Validate the sample mission

```bash
python dste_asset_cli.py validate-mission \
  examples/mission_cr3bp_continuation.yaml

python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_tutorial \
  --dry-run
```

For a YAML mission, the seed path is resolved relative to the mission file.
In this example `dste_lunar_transfer.dste.txt` therefore resolves to
`examples/dste_lunar_transfer.dste.txt`.

## 5. Solve

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_tutorial
```

Generated files include:

```text
runs/cr3bp_tutorial/
  resolved_mission.json
  seed.csv
  solution.csv
  solution.report.json
  solution_dense.csv
  asset_solution.dste.txt
  plots/
```

Read `solution.report.json` before trusting the trajectory. Verify
`solver_converged`, `result_classification`, terminal residual, and bounds.

## 6. Use Spyder

Open `run_mission.py`. Edit these settings near the top:

```python
MISSION_FILE = PROJECT_DIRECTORY / "examples" / "mission_cr3bp_continuation.yaml"
OUTPUT_DIRECTORY = PROJECT_DIRECTORY / "runs" / "cr3bp_tutorial"
DRY_RUN = False
```

Press **F5**. The result remains in the Spyder `report` variable.

## 7. Create a mission from your export

```bash
python dste_asset_cli.py init-from-dste \
  path/to/trajectory.dste.txt \
  --output mission_from_dste.yaml

python dste_asset_cli.py validate-mission mission_from_dste.yaml

python run_mission.py \
  --mission mission_from_dste.yaml \
  --output runs/mission_001
```

Review the generated target and objective. The initial mission is a
starting point, not a mission-requirements definition.

## Troubleshooting

- **ASSET import fails:** verify ASSET in the active Python environment.
- **Seed not found:** make seed paths relative to the mission file.
- **YAML cannot be read:** install PyYAML.
- **DSTE metadata is missing:** inspect the export header and requirements
  in [DSTE export requirements](DSTE_EXPORT_REQUIREMENTS.md).
- **Solver does not converge:** start from a dry run, inspect the seed and
  bounds, and use a continuation schedule.

## Next guides

- [DSTE-to-ASSET walkthrough](DSTE_TO_ASSET.md)
- [Current mission schema](CURRENT_SCHEMA_REQUIREMENTS.md)
- [Python API](PYTHON_API.md)
- [Usage examples](USAGE_EXAMPLES.md)
