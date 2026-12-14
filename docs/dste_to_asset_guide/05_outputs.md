# 5. Read the Outputs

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
