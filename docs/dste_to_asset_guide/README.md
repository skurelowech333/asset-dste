# DSTE to ASSET Guide

This guide follows one trajectory from a DSTE export to an ASSET solution,
plots, reports, and an optional DSTE-compatible export.

**New to DSTE-ASSET? Start with [Getting Started](../GETTING_STARTED.md), then
use this guide for the full export-to-export workflow.**

## Follow the guide in order

| Step | Goal | Outcome |
|---|---|---|
| [1. Prepare the workspace](01_prepare.md) | Install tools and verify the inputs | A working environment and readable DSTE seed |
| [2. Inspect DSTE and create a mission](02_inspect_dste.md) | Inspect the export and generate a starter mission | A validated mission YAML or JSON file |
| [3. Customize the mission](03_define_mission.md) | Define mission intent | Target, constraints, and objective values |
| [4. Run the pipeline](04_run_pipeline.md) | Dry-run and solve | ASSET solution and generated output files |
| [5. Read the outputs](05_outputs.md) | Locate and distinguish each result | A clear understanding of plots, reports, and exports |
| [6. Interpret and troubleshoot](06_interpretation.md) | Validate the numerical result | A convergence and feasibility interpretation |

Do not skip from step 1 directly to step 4: the mission file in step 2 and
its target/constraints in step 3 determine what the solver tries to achieve.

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

The DSTE file supplies the seed and CR3BP constants. The mission file defines
the ASSET model, target, bounds, objective, and output problem. The pipeline
does not infer mission intent from DSTE.

## What is and is not validated

The bridge validates file structure and supported mission fields. ASSET
checks the numerical optimization and terminal residual. It does not certify
vehicle feasibility, collision avoidance, propellant use, or flight readiness.
