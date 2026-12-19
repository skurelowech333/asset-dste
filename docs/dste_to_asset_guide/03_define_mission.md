# 3. Customize the Mission

[Documentation index](../README.md) · [Previous: Inspect DSTE and create a mission](02_inspect_dste.md)

Edit the generated `mission_from_dste.yaml` file, or create a user-owned
mission file. YAML is recommended for editing because it is easier to read
and supports comments:

```yaml
schema: dste-asset-mission-v1

seed:
  path: ./examples/dste_lunar_transfer.dste.txt
  format: dste

model:
  type: earth_moon_cr3bp
  state: [x, y, z, vx, vy, vz]
  controls: [ux, uy, uz]

phases:
  - name: optimized_transfer
    segments: 100
    transcription: LGL7
    control_mode: HighestOrderSpline

target:
  type: user-state
  options:
    state: [0.875, -0.03, 0.0, -0.015, 0.035, 0.0]

constraints:
  control_bounds:
    component_max_m_s2: 0.01
  position_bound_nd: 2.0

objective:
  terms:
    - type: control_effort
      weight: 1.0
    - type: seed_deviation
      weight: 0.02
```

Validate it:

```powershell
python .\dste_asset_cli.py validate-mission .\mission.yaml
```

DSTE supplies the seed, state history, and CR3BP metadata. The user supplies
the model selection, phase layout, target, constraints, and objective.

The generated file is intentionally conservative. It starts with a
`dste-terminal` target. Change the target and objective when defining a new
mission; do not modify the DSTE seed history to encode mission intent.

Supported target types in the current validator are `none`,
`dste-terminal`, `lunar-circular-orbit`, `user-state`, and `circular-orbit`.
The complete field contract is in
[Current schema requirements](../CURRENT_SCHEMA_REQUIREMENTS.md).

**End of step 3:** The mission explicitly defines the intended target,
constraints, and objective, and passes validation.

**Next:** [Run the pipeline](04_run_pipeline.md)
