# 4. Run the Pipeline

[Documentation index](../README.md) · [Previous: Customize the mission](03_define_mission.md)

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

The same file can be opened in Spyder. Edit the paths in the
settings block at the top and press Run.

The pipeline also reports automatic seed diagnostics, including state
envelopes and a suggested position bound. Review those suggestions before
changing mission constraints.

To execute with the mission-aware CLI instead:

```bash
python dste_asset_cli.py solve \
  mission_from_dste.yaml \
  --output runs/mission_001
```

**End of step 4:** The pipeline has written a solution report and output
directory.

**Next:** [Read the outputs](05_outputs.md)
