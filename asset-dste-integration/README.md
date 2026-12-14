# DSTE to ASSET trajectory handoff

## Start Here

For an end-to-end run, begin with the user guide:

```text
docs/dste_to_asset_guide/README.md
```

The shortest workflow is:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\path\to\your\trajectory.dste.txt `
  --output .\mission_from_dste.yaml

# Edit mission_from_dste.yaml, then:
python .\tools\run_mission.py `
  --mission .\mission_from_dste.yaml `
  --output .\runs\mission_001
```

## Repository Layout

```text
run_mission.py             single-file user entry point
dste_asset_cli.py          advanced CLI
mission_*.py               mission and model adapters
tools/                      optional Java, plotting, and DSTE utilities
examples/                  starter mission files
docs/                      user guide and technical documentation
runs/                      new user-generated run directories
results/historical/        archived investigation outputs
tests/                     automated tests
```

ASSET source is intentionally not included. Install or expose the validated
ASSET Python runtime separately in the execution environment.

## Environment Setup

The repository includes `environment.yaml` for environment provisioning. It
installs the Python dependencies and the external ASSET runtime:

```powershell
python -m pip install pyyaml numpy scipy matplotlib
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

Then verify the environment:

```powershell
python -m unittest discover -s tests -q
python .\tools\run_mission.py --dry-run
```

The ASSET source remains external; it is installed into the environment and
is not copied into this repository.

## Input Data

This repository intentionally does not bundle a DSTE distribution or sample
trajectory. Supply an exported DSTE integrated-trajectory file from your own
DSTE session, then use that path in the commands below.

## Files
- `dste_asset_cli.py`: a small file-based CLI bridge. It validates the DSTE file and, when ASSET is installed, sets up an Earth–Moon CR3BP ASSET phase using the DSTE samples as the initial guess.
- `runs/`: new user-generated run directories.
- `results/historical/`: archived outputs from earlier investigations.

## CSV columns and units
`t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd` are the seven columns in the DSTE state rows: nondimensional time, rotating-frame position, and rotating-frame velocity. The header records `GM1`, `GM2` in km^3/s^2 and `lstar` in km. `rP2` is the secondary body's radius normalized by `lstar`; `JC` is the Jacobi constant. The file has `regime=P2;type=CR3BP`.

The CSV is a mechanical reformat of the DSTE rows; values are not converted to inertial coordinates or dimensional SI. Use the matching Earth–Moon CR3BP scaling and rotating-frame convention when creating ASSET state vectors. This is a trajectory seed, not an ASSET-optimized or independently validated solution. Add mission-specific boundary constraints, controls, and objective terms in ASSET before optimization.

## CLI examples
From this directory, inspect and validate the native DSTE file (works without ASSET):

```powershell
python .\dste_asset_cli.py inspect .\path\to\your\trajectory.dste.txt --csv .\runs\seed.csv
```

Run a controlled transfer phase to a 100 km prograde, equatorial circular lunar orbit:

```powershell
python .\dste_asset_cli.py refine .\examples/dste_lunar_transfer.dste.txt --target lunar-circular-orbit --orbit-altitude-km 100 --max-accel-m-s2 0.01 --segments 100 --output .\runs\lunar_orbit\solution.csv
```

`--target lunar-circular-orbit` selects the target. `--orbit-altitude-km` sets altitude above the lunar radius in the DSTE header. `--max-accel-m-s2` sets the componentwise acceleration bound. The target orbit is equatorial and prograde; its arrival longitude is derived from the DSTE trajectory's terminal position. The powered ODE adds three rotating-frame acceleration controls, and the phase minimizes the integral of their squared magnitude. The objective is a control-effort proxy, not propellant or fuel-optimality. ASSET's documented ODE/phase API supports controlled dynamics and integral objectives. [Controlled ODE example](https://alabamaasrl.github.io/asset_asrl/examples/ReentryExample.html), [integral control-effort example](https://alabamaasrl.github.io/asset_asrl/examples/CartPole.html).

Powered solves also apply a default absolute `x/y/z` path bound of `2.0`
nondimensional units through `--max-position-nd`. This prevents an otherwise
unconstrained optimizer from taking a large, nonphysical-looking excursion.
If the target is infeasible within that region, the CLI automatically retries
with bounds of `4.0` and then `6.0` (or the value supplied with
`--max-position-nd-max`). The JSON report records every bound attempted and
which bound produced the returned solution.

## DSTE metadata provenance

The normal `tools/run_mission.py` pipeline automatically converts the DSTE seed to
`seed.csv` and discovers an adjacent metadata sidecar when one exists. DSTE
does not currently export that sidecar natively. For the present
investigation, `tools/DsteMetadataExtractor.java` is our custom parser. It reads
the DSTE trajectory and patch-points configuration and writes derived
statistics. The observed position envelope is explicitly labeled as inferred
from the completed trajectory, not as a solver-enforced DSTE constraint:

```powershell
javac .\tools\DsteMetadataExtractor.java
java -cp .\tools DsteMetadataExtractor `
  .\examples/dste_lunar_transfer.dste.txt `
  ".\2026 DSTE Download\dste\missionplans\patchpointsconfigfile.json" `
  .\dste_metadata.json
```

This manual command is only needed when creating the bridge artifact for an
existing DSTE export:

```powershell
python .\dste_asset_cli.py refine .\examples/dste_lunar_transfer.dste.txt `
  --dste-metadata .\dste_metadata.json `
  --target lunar-circular-orbit `
  --segments 100 `
  --output .\asset_refined.csv
```

When metadata is discovered or supplied, automatic position-bound relaxation is disabled.
This prevents ASSET from silently leaving the DSTE-observed region; if the
target is infeasible, the report returns `terminal_target_missed` and identifies
the metadata file as the bound source.

## Generic mission specifications
Mission-specific settings can be moved out of the command line into a JSON
specification. This is the beginning of the model/mission/solver separation:

```powershell
python .\dste_asset_cli.py validate-mission .\examples\mission_lunar_terminal.json

python .\dste_asset_cli.py refine .\examples/dste_lunar_transfer.dste.txt `
  --mission .\examples\mission_lunar_terminal.json `
  --output .\asset_mission_refined.csv
```

The specification contains the model type, state/control names, phases, mesh,
target, bounds, and objective terms. The current adapter implements
`earth_moon_cr3bp`; additional ASSET model adapters can be added without
changing the DSTE importer, plotting, or export commands.

For a true linked multiphase solve, define multiple entries in `phases`. Each
phase receives its own ASSET mesh and is linked to the next phase in state and
time. `seed_deviation` is a quadratic reference-tracking objective evaluated
over each phase's DSTE seed chord:

```powershell
python .\dste_asset_cli.py refine .\examples/dste_lunar_transfer.dste.txt `
  --mission .\examples\mission_multiphase_terminal.json `
  --output .\runs\multiphase_refined\solution.csv

python .\dste_asset_cli.py plot .\examples/dste_lunar_transfer.dste.txt `
  .\runs\multiphase_refined\solution.csv `
  --output-dir .\runs\multiphase_refined\plots
```

The reusable ASSET translation helpers are in `asset_mission_adapter.py`.
They use ASSET's documented `OptimalControlProblem`,
`addForwardLinkEqualCon`, `addIntegralObjective`, and phase-bound APIs. No
ASSET source modification is required for this layer. ASSET is an external
runtime dependency and is not bundled in this end-user bridge repository.

The run fixes the DSTE initial state and final time and constrains the terminal state to the generated circular-orbit state. The CSV adds `ux_nd,uy_nd,uz_nd` control columns. `--target none` runs the ballistic phase without a terminal target. DSTE remains a separate licensed desktop app: export/save a trajectory from DSTE, then pass that file to this CLI. This prototype does not launch DSTE or generate a new DSTE trajectory.

## Run result
The included 100-segment powered solve reported `Optimal Solution Found` with equality-constraint residual `1.24e-12`; the terminal target residual was below `1e-28`. The maximum acceleration component reached the configured `0.01 m/s^2` bound. The arc departs substantially from the DSTE seed, so this is a demonstration of a targeted ASSET solve, not a validated mission trajectory. Replace the demonstration target geometry, acceleration limit, and control objective with mission and vehicle requirements before using it for design decisions.

Historical outputs from this demonstration are preserved under
`results/historical/`. New runs should use a dedicated directory under
`runs/`.

## Visualize the ASSET solution in DSTE
Convert the ASSET CSV to DSTE's native integrated-trajectory text file. The template provides the system constants and regime metadata:

```powershell
python .\dste_asset_cli.py export-dste `
  .\runs\multiphase_refined\solution.csv `
  --template .\examples/dste_lunar_transfer.dste.txt `
  --output .\runs\multiphase_refined\asset_solution.dste.txt
```

Open DSTE's Trajectory 3D Viewer and drag
`runs/multiphase_refined/asset_solution.dste.txt` into it. DSTE's file format
does not carry control values, so keep the solution CSV alongside it for
analysis.

## Plot DSTE versus ASSET
Generate a 3D trajectory comparison, an x-y projection, position histories,
and (for powered solutions) a control-history plot:

```powershell
python .\dste_asset_cli.py plot `
  .\examples/dste_lunar_transfer.dste.txt `
  .\runs\multiphase_refined\solution.csv `
  --output-dir .\runs\multiphase_refined\plots
```

The command writes `trajectory_comparison.png`, `state_comparison.png`, and
`asset_controls.png` when the ASSET CSV contains `ux_nd`, `uy_nd`, and `uz_nd`.

On Windows, `tools\open_in_dste.ps1` is an experimental launcher that starts
DSTE and calls its integrated-trajectory parser and renderer. Run it from
PowerShell:

```powershell
.\tools\open_in_dste.ps1
```

Pass a different trajectory as the first argument. The script uses `DsteTrajectoryLauncher.java` and the bundled DSTE jar; DSTE itself does not accept trajectory paths as command-line arguments. In the current desktop session, the launcher starts DSTE but the viewer remains on its home screen, so this route still needs an integration adjustment before it can be relied on to display a trajectory.

## Generic mission extensions

The mission layer supports explicit phase boundary states and generic state/control box path constraints. `examples\mission_generic_waypoint.json` shows a two-phase waypoint mission. The model registry also includes a controlled nondimensional two-body adapter configured with `mu_km3_s2` and `lstar_km`; see `examples\mission_two_body.json`. These adapters keep the mission schema independent from the DSTE CR3BP seed format and report the ASSET solver convergence flag separately from terminal residuals.

## Mission-centered workflow

A mission can own its seed path and run as a self-contained case:

```powershell
python .\dste_asset_cli.py init-mission --model cr3bp --output .\mission.json
python .\dste_asset_cli.py solve .\mission.json --dry-run
python .\dste_asset_cli.py solve .\mission.json
```

Set `seed.path` in the generated JSON to a DSTE, CSV, or JSON seed. The solve command writes a run directory containing `resolved_mission.json`, `solution.csv`, and the ASSET report. The `--dry-run` mode validates the seed and prints the model, phases, target, sample count, and time span before invoking ASSET.

## Single-file workflow

For most users, the only file they need to open is `tools/run_mission.py`. It
automatically converts the configured DSTE seed to canonical CSV, runs ASSET,
generates comparison plots, writes a dense visualization CSV, and exports the
optimized trajectory back to DSTE format:

```powershell
python .\tools\run_mission.py
```

For Spyder, open `tools/run_mission.py`, edit `MISSION_FILE` and
`OUTPUT_DIRECTORY` inside the `if __name__ == "__main__":` block, and press
Run. The resulting Python dictionary is available as `report`. The complete
pipeline is documented in [`docs/USAGE_EXAMPLES.md`](docs/USAGE_EXAMPLES.md).

Command-line users can override the same settings without editing the file:

```powershell
python .\tools\run_mission.py --mission .\examples\mission_cr3bp_continuation.yaml --output .\runs\cr3bp
```

Use `--dry-run` to check the mission before solving:

```powershell
python .\tools\run_mission.py --dry-run
```

For complete DSTE-to-ASSET examples, including inspection, mission
validation, optimization, plotting, DSTE export, native two-body seeds, and
Spyder usage, see
[`docs/USAGE_EXAMPLES.md`](docs/USAGE_EXAMPLES.md).

For one document covering each optimization intent, see
[`docs/OPTIMIZATION_EXAMPLES.md`](docs/OPTIMIZATION_EXAMPLES.md).

The implemented mission and seed requirements are documented in
[`docs/CURRENT_SCHEMA_REQUIREMENTS.md`](docs/CURRENT_SCHEMA_REQUIREMENTS.md).

The documentation index is in [`docs/README.md`](docs/README.md). The
end-to-end workflow is broken into digestible chunks in
[`docs/dste_to_asset_guide/README.md`](docs/dste_to_asset_guide/README.md).

Users who prefer not to use a terminal can double-click
`tools/launch_mission_gui.bat`. See [`docs/GUI_GUIDE.md`](docs/GUI_GUIDE.md).

For the proposed DSTE trajectory-plus-metadata sidecar, see
[`docs/DSTE_EXPORT_REQUIREMENTS.md`](docs/DSTE_EXPORT_REQUIREMENTS.md).
The current repository sidecar is generated by our custom
`DsteMetadataExtractor.java` parser; it is not yet a native DSTE export.

After placing a DSTE export in the repository, a starter mission can be
generated automatically:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml
```

Mission files may be JSON, YAML, or YML. YAML support requires PyYAML:

```powershell
pip install pyyaml
python .\tools\run_mission.py --mission .\examples\mission_cr3bp_transfer_optimization.yaml
```
