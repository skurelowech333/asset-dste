# 5. Read the Outputs

[Documentation index](../README.md) · [Previous: Run the pipeline](04_run_pipeline.md)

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

## Report fields to check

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

**End of step 5:** You can identify the seed, solved trajectory, report,
plots, and DSTE export in the output directory.

**Next:** [Interpret and troubleshoot](06_interpretation.md)
