# Python API

The high-level API builds the same mission YAML consumed by the CLI, so a
user can begin with Python methods and still inspect or customize the
generated mission.

```python
from asset_api import Mission

mission = (
    Mission.create(
        model="two_body",
        seed="elliptic_transfer.csv",
        segments=80,
    )
    .set_model_options(mu_km3_s2=398600.4418, lstar_km=7000.0)
    .set_target_state([1.05, 0.0, 0.0, 0.0, 0.95, 0.0])
    .set_position_bound(2.0)
    .set_control_limit(0.001)
    .add_objective("control", weight=1.0)
)

mission.save("mission.yaml")
print(mission.dry_run())
report = mission.solve("runs/two_body_api")
```

For an EPPR/N-body study, the continuation schedule is configured without
writing solver code:

```python
mission.set_dynamics_continuation(
    [0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0],
    on_failure="retry_with_smaller_step",
    min_step=0.01,
    max_retries=8,
)
mission.save("mission_eppr.yaml")
mission.export_script("run_eppr.py")
```

The retry policy inserts midpoint stages when a continuation value fails.
Each successful midpoint is reused as the initial guess for the next retry.

For a seed that is already expressed in the model's native frame, disable
frame conversion explicitly. The continuation then optimizes directly in
that frame:

```python
mission = (
    Mission.create(model="eppr", frame="eppr")
    .use_seed("eppr_seed.csv", format="csv", frame="model")
    .set_dynamics_continuation([0.0, 0.25, 0.5, 0.75, 1.0])
)
```

`frame="model"` means that no CR3BP-to-ephemeris transformation is applied.
The model adapter owns the coordinates, while the continuation reuses each
stage's native-frame solution as the next stage's initial guess.

The generated YAML remains the authoritative, editable mission description.
`export_script()` creates a conventional Python entry point for users who
want to add custom constraints or objectives after the initial setup.
