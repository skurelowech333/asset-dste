# Usage Examples

Run commands from the repository root. Use `python` or `python3` according
to your platform and environment.

## Inspect a DSTE export

```bash
python dste_asset_cli.py inspect \
  examples/dste_lunar_transfer.dste.txt
```

Write the canonical seed history to CSV:

```bash
python dste_asset_cli.py inspect \
  examples/dste_lunar_transfer.dste.txt \
  --csv runs/inspection/seed.csv
```

The CSV columns are:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

## Generate and validate a mission

```bash
python dste_asset_cli.py init-from-dste \
  examples/dste_lunar_transfer.dste.txt \
  --output mission_from_dste.yaml

python dste_asset_cli.py validate-mission mission_from_dste.yaml
```

For a JSON mission:

```bash
python dste_asset_cli.py init-mission \
  --model cr3bp \
  --output mission_template.json
```

Replace `seed.path` with the actual DSTE, CSV, or JSON seed before solving.
Relative paths are resolved relative to the mission file.

## Run with the standard mission runner

Dry run:

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --dry-run
```

Solve:

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_example
```

## Run directly from the mission CLI

```bash
python dste_asset_cli.py solve \
  examples/mission_cr3bp_continuation.yaml \
  --dry-run

python dste_asset_cli.py solve \
  examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_direct
```

## Advanced CR3BP refine command

Match the DSTE terminal state:

```bash
python dste_asset_cli.py refine \
  examples/dste_lunar_transfer.dste.txt \
  --target dste-terminal \
  --segments 100 \
  --output runs/refined_dste/solution.csv
```

Apply a powered mission and circular-lunar target:

```bash
python dste_asset_cli.py refine \
  examples/dste_lunar_transfer.dste.txt \
  --target lunar-circular-orbit \
  --orbit-altitude-km 100 \
  --max-accel-m-s2 0.01 \
  --segments 100 \
  --output runs/lunar_100km/solution.csv
```

The acceleration value is a componentwise maximum in m/s^2, not a total
acceleration magnitude.

## Plot an ASSET result

```bash
python dste_asset_cli.py plot \
  examples/dste_lunar_transfer.dste.txt \
  runs/cr3bp_direct/solution.csv \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output-dir runs/cr3bp_direct/plots \
  --smooth-samples 2000 \
  --smooth-csv runs/cr3bp_direct/solution_dense.csv
```

For the standard `run_mission.py` pipeline, plotting and dense interpolation
are automatic for DSTE-backed seeds.

## Export ASSET states back to DSTE

```bash
python dste_asset_cli.py export-dste \
  runs/cr3bp_direct/solution.csv \
  --template examples/dste_lunar_transfer.dste.txt \
  --output runs/cr3bp_direct/asset_solution.dste.txt
```

DSTE integrated-trajectory files cannot carry ASSET control values. Keep
`solution.csv` for controls and the export for DSTE state visualization.

## Use the Python API

```python
from asset_api import Mission

mission = (
    Mission.create(
        model="earth_moon_cr3bp",
        seed="examples/dste_lunar_transfer.dste.txt",
        segments=100,
    )
    .match_seed_terminal()
    .set_position_bound(2.0)
    .set_control_limit(0.01)
    .add_objective("control_effort", weight=1.0)
)

mission.save("mission_from_api.yaml")
print(mission.dry_run())
report = mission.solve("runs/from_python")
print(report["result_classification"])
```

Paths passed to `Mission.save()` determine the root used to resolve relative
seed paths later.

## Mission schema and output reference

- [Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md)
- [Python API](PYTHON_API.md)
- [End-to-end guide](dste_to_asset_guide/README.md)
- [Architecture](ARCHITECTURE.md)
