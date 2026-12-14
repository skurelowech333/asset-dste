# Current Mission Schema Requirements

The implemented mission format is `dste-asset-mission-v1`. JSON, YAML, and
YML files are accepted; YAML support requires PyYAML.

## Top-level fields

```yaml
schema: dste-asset-mission-v1
seed:
  path: examples/dste_lunar_transfer.dste.txt
  format: dste
model:
  type: earth_moon_cr3bp
phases:
  - name: transfer
    segments: 100
target:
  type: dste-terminal
constraints: {}
objective:
  terms: []
```

| Field | Requirement |
|---|---|
| `schema` | Recommended as `dste-asset-mission-v1`; not strictly required by every validator |
| `seed.path` | Required for mission-centered solve |
| `seed.format` | `dste`, `csv`, `native_csv`, or `json` |
| `model.type` | `earth_moon_cr3bp`, `two_body`, `eppr`, or `nbody` |
| `phases` | Non-empty list |
| `target` | Optional object; defaults to `none` |
| `constraints` | Optional object |
| `objective.terms` | Optional objective list |
| `continuation.dynamics` | Optional perturbation schedule |

Relative seed paths are resolved relative to the mission file.

## Seed formats

| Format | Expected content |
|---|---|
| `dste` | DSTE integrated-trajectory text |
| `csv` | Seven-column canonical state history |
| `native_csv` | Canonical state history with model-native units |
| `json` | JSON state history supported by the seed reader |

Canonical CSV columns are:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

## Models

### Earth-Moon CR3BP

```yaml
model:
  type: earth_moon_cr3bp
  state: [x, y, z, vx, vy, vz]
  controls: [ux, uy, uz]
```

No model options are required. Gravitational constants and normalization come
from the DSTE/seed metadata.

### Two-body

```yaml
model:
  type: two_body
  frame: inertial
  options:
    mu_km3_s2: 398600.4418
    lstar_km: 7000.0
```

Both options are required. Units and seed states must match the two-body
normalization.

### EPPR

Required options:

- `P1_name`
- `P2_name`
- `P1_mu_km3_s2`
- `P2_mu_km3_s2`
- `lstar_km`
- `epoch_jd0`
- `epoch_jdf`

Optional options include `ephemeris_samples`, `spice_frame`,
`spice_kernels`, `active_alt_bodies`, and `enable_j2`.

### N-body

Required options:

- `P1_name`
- `P1_mu_km3_s2`
- `lstar_km`
- `epoch_jd0`
- `epoch_jdf`

Optional options include `ephemeris_samples`, `spice_frame`,
`spice_kernels`, `alternate_bodies`, `enable_j2`, and `enable_p1_acc`.

## Phases

```yaml
phases:
  - name: transfer
    segments: 100
    transcription: LGL7
    control_mode: HighestOrderSpline
    time:
      free_final: false
```

Every phase requires a non-empty `name`. `segments` must be at least 2.
Optional `initial_state` and `final_state` fields require six numbers.

## Targets

```yaml
target:
  type: user-state
  options:
    state: [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
```

Supported target types:

- `none`
- `dste-terminal`
- `lunar-circular-orbit`
- `circular-orbit` with positive `options.radius_nd`
- `user-state` with exactly six values

State values must use the model's frame and normalization.

## Constraints

```yaml
constraints:
  position_bound_nd: 2.0
  control_bounds:
    component_max_m_s2: 0.01
  path:
    - type: state_box
      indices: [2]
      lower: [-0.15]
      upper: [0.15]
```

`position_bound_nd` is positive and symmetric. Control bounds are
componentwise. State/control box lower and upper arrays must match their
`indices` array.

## Objectives

```yaml
objective:
  terms:
    - type: control_effort
      weight: 1.0
    - type: seed_deviation
      weight: 0.02
```

Known types are `control_effort`, `seed_deviation`, `time_of_flight`, and
`fuel`. Unknown types are passed to adapters but may not be solver-supported.
Weights must be non-negative.

## Dynamics continuation

```yaml
continuation:
  dynamics:
    parameter: perturbation_scale
    values: [0.0, 0.25, 0.5, 0.75, 1.0]
    on_failure: retry_with_smaller_step
    min_step: 0.01
    max_retries: 8
```

Values must be at least two, strictly increasing, begin at exactly `0.0`,
end at exactly `1.0`, and remain in `[0.0, 1.0]`. Failure policies are
`stop`, `raise`, and `retry_with_smaller_step`. The two-body adapter does
not support dynamics continuation.
