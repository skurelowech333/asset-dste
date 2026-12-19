# Documentation Index

## New to the project?

Follow these pages in order. They form one complete first-use path:

1. [Getting Started](GETTING_STARTED.md) — install dependencies, verify the
   checkout, and run the included example.
2. [DSTE to ASSET Guide](DSTE_TO_ASSET.md) — prepare the workspace, create
   and customize a mission, run the pipeline, and interpret its outputs.

The DSTE to ASSET guide is a single page; verify each section's stated
outcome as you work through it.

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

## Source of truth

- [Getting Started](GETTING_STARTED.md) is the canonical setup and first
  dry-run procedure.
- [DSTE to ASSET Guide](DSTE_TO_ASSET.md) is the canonical end-to-end
  walkthrough.
- [Usage examples](USAGE_EXAMPLES.md) is the command and API recipe
  reference; [Examples](../examples/README.md) catalogs checked-in inputs
  and fixture-specific notes.
- [Current schema requirements](CURRENT_SCHEMA_REQUIREMENTS.md) defines
  mission-file fields; use [Python API](PYTHON_API.md) for the public Python
  interface.
- The root [README](../README.md) is the project overview and entry-point
  index, not a second step-by-step guide.

## Documentation conventions

- Commands beginning at the repository root assume the working directory
  contains `run_mission.py`, `dste_asset_cli.py`, and `examples/`.
- Paths such as `runs/example/` are generated; they do not need to exist
  before running a command.
- “DSTE” means an exported integrated-trajectory text file unless a
  native two-column-agnostic seed format is explicitly named.
- A solved trajectory is not automatically a physically validated mission.
  Residuals, bounds, units, and model assumptions must be reviewed.
