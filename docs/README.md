# Documentation Index

## New to the project?

Follow these pages in order. They form one complete first-use path:

1. [Getting Started](GETTING_STARTED.md) — install dependencies, verify the
   checkout, and run the included example.
2. [Prepare the workspace](dste_to_asset_guide/01_prepare.md) — set up the
   repository and confirm DSTE seed requirements.
3. [Inspect DSTE and create a mission](dste_to_asset_guide/02_inspect_dste.md)
   — inspect the export and generate a starter mission.
4. [Customize the mission](dste_to_asset_guide/03_define_mission.md) — define
   the target, constraints, and objective.
5. [Run the pipeline](dste_to_asset_guide/04_run_pipeline.md) — perform a dry
   run, solve, and generate outputs.
6. [Read the outputs](dste_to_asset_guide/05_outputs.md) — identify result,
   plot, seed, and export files.
7. [Interpret and troubleshoot](dste_to_asset_guide/06_interpretation.md) —
   check convergence and diagnose common problems.

When following this path, stop after each step and verify the stated outcome
before moving to the next page.

## Documentation by task

| Task | Read |
|---|---|
| Run a command already known to work | [Usage examples](USAGE_EXAMPLES.md) |
| Look up an exact mission-file field | [Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md) |
| Build missions or trade studies in Python | [Python API](PYTHON_API.md) |
| Understand modules, data flow, and assumptions | [Architecture](ARCHITECTURE.md) |
| Understand the DSTE seed contract | [DSTE input contract](DSTE_INPUT_CONTRACT.md) |
| Review legacy DSTE export behavior | [DSTE export requirements](DSTE_EXPORT_REQUIREMENTS.md) |
| Configure EPPR or N-body continuation | [Ephemeris continuation](ephemeris_continuation.md) |
| Understand the trajectory file format | [Trajectory interchange v1](TRAJECTORY_INTERCHANGE_V1.md) |
| Run the checked-in examples | [Examples](../examples/README.md) |

## Documentation conventions

- Commands beginning at the repository root assume the working directory
  contains `run_mission.py`, `dste_asset_cli.py`, and `examples/`.
- Paths such as `runs/example/` are generated; they do not need to exist
  before running a command.
- “DSTE” means an exported integrated-trajectory text file unless a
  native two-column-agnostic seed format is explicitly named.
- A solved trajectory is not automatically a physically validated mission.
  Residuals, bounds, units, and model assumptions must be reviewed.
