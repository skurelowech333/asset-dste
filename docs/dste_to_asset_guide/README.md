# DSTE to ASSET Guide

This guide follows one trajectory from a DSTE export to an ASSET solution,
plots, reports, and an optional DSTE-compatible export.

Follow the chunks in order:

1. [Prepare the workspace](01_prepare.md)
2. [Create and validate the mission](02_inspect_dste.md)
3. [Customize the mission definition](03_define_mission.md)
4. [Run the optimization](04_run_pipeline.md)
5. [Read plots and outputs](05_outputs.md)
6. [Interpret and troubleshoot](06_interpretation.md)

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
