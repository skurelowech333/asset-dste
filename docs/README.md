# Documentation Index

## Choose a starting point

| If you want to... | Read |
|---|---|
| Install and run the first example | [Getting Started](GETTING_STARTED.md) |
| Follow DSTE export through ASSET and back to DSTE | [DSTE-to-ASSET guide](dste_to_asset_guide/README.md) |
| Copy commands for a specific workflow | [Usage examples](USAGE_EXAMPLES.md) |
| Find exact mission-file fields | [Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md) |
| Build missions in Python | [Python API](PYTHON_API.md) |
| Understand modules and data flow | [Architecture](ARCHITECTURE.md) |
| Define DSTE assumptions and responsibilities | [DSTE export requirements](DSTE_EXPORT_REQUIREMENTS.md) |
| Track trajectory interchange support and gaps | [Trajectory interchange capability matrix](TRAJECTORY_INTERCHANGE_V1.md#bridge-capability-matrix) |
| Run or configure EPPR/N-body continuation | [Ephemeris continuation](ephemeris_continuation.md) |

## End-to-end guide

1. [Prepare the workspace](dste_to_asset_guide/01_prepare.md)
2. [Inspect the DSTE export](dste_to_asset_guide/02_inspect_dste.md)
3. [Customize the mission](dste_to_asset_guide/03_define_mission.md)
4. [Run the pipeline](dste_to_asset_guide/04_run_pipeline.md)
5. [Read the outputs](dste_to_asset_guide/05_outputs.md)
6. [Interpret and troubleshoot](dste_to_asset_guide/06_interpretation.md)

## Documentation conventions

- Commands beginning at the repository root assume the working directory
  contains `run_mission.py`, `dste_asset_cli.py`, and `examples/`.
- Paths such as `runs/example/` are generated; they do not need to exist
  before running a command.
- “DSTE” means an exported integrated-trajectory text file unless a
  native two-column-agnostic seed format is explicitly named.
- A solved trajectory is not automatically a physically validated mission.
  Residuals, bounds, units, and model assumptions must be reviewed.
