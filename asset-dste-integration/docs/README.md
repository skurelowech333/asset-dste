# DSTE to ASSET Guide

This guide follows one trajectory from a DSTE export to an ASSET solution,
plots, reports, and an optional DSTE-compatible export.

Read the chunks in order:

1. [Prepare the workspace](01_prepare.md)
2. [Create and validate the mission](02_inspect_dste.md)
3. [Customize the mission definition](03_define_mission.md)
4. [Run the optimization](04_run_pipeline.md)
5. [Read plots and outputs](05_outputs.md)
6. [Interpret and troubleshoot](06_interpretation.md)

The shortest path is:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml

python .\tools\run_mission.py --mission .\mission_from_dste.yaml
```

The mission file is the user-owned definition of the ASSET problem. The
DSTE file supplies the trajectory seed and DSTE metadata. Seed inspection is
performed automatically during mission generation and the pipeline dry run;
the standalone `inspect` command remains available for diagnostics.
