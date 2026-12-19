# DSTE to ASSET Guide

This guide follows one trajectory from a DSTE export to an ASSET solution,
plots, reports, and an optional DSTE-compatible export.

**New to DSTE-ASSET? Start with [Getting Started](GETTING_STARTED.md), then
use this guide for the full export-to-export workflow.**

The DSTE file supplies the seed and CR3BP constants. The mission file defines
the ASSET model, target, bounds, objective, and output problem. The pipeline
does not infer mission intent from DSTE.

Do not skip from preparing the workspace directly to running the solver: the
mission's target and constraints determine what the solver tries to achieve.

## 1. Prepare the workspace

Run commands from the repository root.

Install the environment from the repository setup file:

```powershell
python -m pip install .
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

Project dependencies are declared in `pyproject.toml` and installed by
`python -m pip install .`. ASSET is installed separately as an external
dependency; it is not bundled in this repository.

Confirm the tool is available:

```powershell
python .\dste_asset_cli.py --help
python .\run_mission.py --help
```

Place the DSTE integrated trajectory somewhere stable, for example:

```text
examples/dste_lunar_transfer.dste.txt
```

The current DSTE reader expects metadata for:

```text
GM1
GM2
lstar
regime=P2;TYPE=CR3BP
```

Each trajectory row must contain:

```text
t x y z vx vy vz
```

For CSV missions, the seed must provide canonical columns:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

JSON seeds are supported by the mission reader. See
[Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md).

**Outcome:** `dste_asset_cli.py --help` and `run_mission.py --help` work, and
the DSTE seed is readable.

## 2. Inspect DSTE and create a mission

Inspection is native to mission generation and the dry-run step. Users do
not need a separate inspection command for the normal workflow.

Generate a starter mission directly from the DSTE output:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml
```

This command reads and validates the DSTE metadata and trajectory while
creating the initial mission definition. The output extension controls the
format: `.json` writes JSON and `.yaml` or `.yml` writes human-readable YAML.

The generator stores the resolved DSTE path in `seed.path`. Move
`mission_from_dste.yaml` without moving or copying the DSTE export and the
mission can break, so inspect the generated path before sharing the mission.

The solve derives the observed position envelope directly from the seed
samples, so no metadata sidecar is required. The envelope is recorded in the
report with `position_bound_source: trajectory_samples`.

For standalone diagnostics, the inspection command remains available:

```powershell
python .\dste_asset_cli.py inspect .\examples/dste_lunar_transfer.dste.txt
```

For standalone use, a canonical CSV copy can also be exported:

```powershell
python .\dste_asset_cli.py inspect `
  .\examples/dste_lunar_transfer.dste.txt `
  --csv .\runs\dste_seed\seed.csv
```

The inspection step checks:

- required DSTE metadata;
- seven values per row;
- finite values;
- strictly increasing time; and
- supported CR3BP regime.

At this point DSTE has supplied the seed. It has not supplied the new ASSET
mission target, objective, or path constraints.

Validate the generated YAML mission:

```powershell
python .\dste_asset_cli.py validate-mission .\mission_from_dste.yaml
```

**Outcome:** The mission file has a valid seed path and passes the mission
validator.

## 3. Customize the mission

Edit the generated `mission_from_dste.yaml` file, or create a user-owned
mission file. YAML is recommended for editing because it is easier to read
and supports comments:

```yaml
schema: dste-asset-mission-v1

seed:
  path: ./examples/dste_lunar_transfer.dste.txt
  format: dste

model:
  type: earth_moon_cr3bp
  state: [x, y, z, vx, vy, vz]
  controls: [ux, uy, uz]

phases:
  - name: optimized_transfer
    segments: 100
    transcription: LGL7
    control_mode: HighestOrderSpline

target:
  type: user-state
  options:
    state: [0.875, -0.03, 0.0, -0.015, 0.035, 0.0]

constraints:
  control_bounds:
    component_max_m_s2: 0.01
  position_bound_nd: 2.0

objective:
  terms:
    - type: control_effort
      weight: 1.0
    - type: seed_deviation
      weight: 0.02
```

Validate it:

```powershell
python .\dste_asset_cli.py validate-mission .\mission.yaml
```

DSTE supplies the seed, state history, and CR3BP metadata. The user supplies
the model selection, phase layout, target, constraints, and objective.

The generated file is intentionally conservative. It starts with a
`dste-terminal` target. Change the target and objective when defining a new
mission; do not modify the DSTE seed history to encode mission intent.

Supported target types in the current validator are `none`,
`dste-terminal`, `lunar-circular-orbit`, `user-state`, and `circular-orbit`.
The complete field contract is in
[Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md).

**Outcome:** The mission explicitly defines the intended target, constraints,
and objective, and passes validation.

## 4. Run the pipeline

First perform a dry run:

```powershell
python .\run_mission.py `
  --mission .\mission_from_dste.yaml `
  --dry-run
```

The dry run reports the seed, model, phases, target, sample count, and time
span without invoking ASSET.

Run the complete pipeline:

```powershell
python .\run_mission.py `
  --mission .\mission_from_dste.yaml `
  --output .\runs\mission_001
```

For a DSTE seed, the pipeline automatically:

1. reads the DSTE trajectory;
2. writes `seed.csv`;
3. resolves the mission;
4. runs ASSET;
5. writes the solution and report;
6. generates comparison plots;
7. writes a dense visualization CSV; and
8. exports the solution to DSTE format.

The canonical seed CSV is always written automatically as:

```text
runs/mission_001/seed.csv
```

It has the standardized columns:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

No separate `inspect --csv` command is required for the normal workflow.

The same file can be opened in Spyder. Edit the paths in the settings block
at the top and press Run.

The pipeline also reports automatic seed diagnostics, including state
envelopes and a suggested position bound. Review those suggestions before
changing mission constraints.

To execute with the mission-aware CLI instead:

```bash
python dste_asset_cli.py solve \
  mission_from_dste.yaml \
  --output runs/mission_001
```

**Outcome:** The pipeline has written a solution report and output directory.

## 5. Read the outputs

A completed DSTE-backed run contains:

```text
runs/mission_001/
  resolved_mission.json
  seed.csv
  solution.csv
  solution.report.json
  solution_dense.csv
  asset_solution.dste.txt
  asset_solution.manifest.json
  plots/
    trajectory_comparison.png
    secondary_body_zoom.png
    state_comparison.png
    asset_controls.png
```

The plots show:

- DSTE seed versus ASSET trajectory;
- secondary-body or local geometry;
- state-history comparison; and
- ASSET control history.

`solution.csv` is the authoritative ASSET result. `solution_dense.csv` is a
visualization interpolation and must not be confused with additional solved
collocation nodes.

`seed.csv` is created automatically from the DSTE trajectory. It is the
canonical input-state copy, not an optimized result.

The exported DSTE file contains the state history and uses the original DSTE
file as its metadata template. Controls remain in the companion ASSET CSV.

### Report fields to check

Before plotting or exporting, open `solution.report.json` and check:

| Field | Meaning |
|---|---|
| `solver_converged` | ASSET convergence flag |
| `solver_flags` | ASSET or driver return flags |
| `result_classification` | Combined solver and feasibility classification |
| `terminal_target_residual_nd` | Residual against the resolved target |
| `max_control_m_s2` | Maximum reported control acceleration |
| `position_bound_auto_relaxed` | Whether a retry expanded the position bound |
| `continuation` | Continuation stages and their reports |

`solution_dense.csv` is interpolation for display and analysis. It is not an
additional ASSET collocation solution.

**Outcome:** You can identify the seed, solved trajectory, report, plots, and
DSTE export in the output directory.

## 6. Interpret and troubleshoot

Always check solver status and residual together:

```json
{
  "solver_converged": true,
  "solver_flags": ["ConvergenceFlags.CONVERGED"],
  "result_classification": "CONVERGED_VALID",
  "terminal_target_residual_nd": 4.4e-25
}
```

A small terminal residual alone does not prove convergence.

The result classification is intended to make automated pipelines safer:

```text
CONVERGED_VALID
CONVERGED_FEASIBILITY
TARGET_REACHED_BUT_SOLVER_FAILED
DIVERGED
```

### Expected DSTE-terminal result

If the target is `dste-terminal`, the ASSET result should remain close to the
DSTE seed. This is a handoff and transcription test.

### Expected user-defined result

If the target is `user-state`, the ASSET result may depart from DSTE. The
departure is meaningful when the solver converges and the target, controls,
and constraints are physically consistent.

### Common problems

**Missing seed**

Check that `seed.path` is relative to the mission file, not the current
terminal directory.

**Wrong model**

Do not use a CR3BP DSTE seed as evidence for a physically comparable two-body
mission. Use a native two-body seed for that purpose.

**Diverged fuel case**

The current fuel term is a smoothed control-norm proxy, not mass-depletion
fuel optimization. Use continuation and a model-consistent seed.

**Unexpectedly identical result**

Check whether the mission target is `dste-terminal` and whether seed tracking
dominates the objective.

**Path or control violation**

Review `solution.report.json`, the active bounds, phase definitions, and
control units before changing solver settings.

### Interpretation checklist

1. Confirm the solver converged.
2. Confirm the classification is `CONVERGED_VALID`.
3. Confirm the terminal residual is within the mission tolerance.
4. Confirm state and control units match the model.
5. Check position and control bounds.
6. Compare the seed and solution plots.
7. Review continuation-stage deviation.
8. Treat fuel, collision, and vehicle constraints as unverified unless
   explicitly modeled and checked.

**For more detail:** [Current mission schema](CURRENT_SCHEMA_REQUIREMENTS.md),
[Python API](PYTHON_API.md), or [Usage examples](USAGE_EXAMPLES.md).

## Fastest verified path

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml

python .\run_mission.py --mission .\mission_from_dste.yaml
```

Run from the repository root. `--dry-run` is useful before the first solve:

```bash
python dste_asset_cli.py validate-mission \
  examples/mission_cr3bp_continuation.yaml

python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/mission_001 \
  --dry-run
```

## What is and is not validated

The bridge validates file structure and supported mission fields. ASSET
checks the numerical optimization and terminal residual. It does not certify
vehicle feasibility, collision avoidance, propellant use, or flight
readiness.
