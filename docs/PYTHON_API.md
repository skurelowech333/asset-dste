# Python API

The high-level Python API builds the same mission specification used by the
command-line interface. Use it to configure a mission fluently, save an
editable JSON or YAML file, inspect a dry run, and run the solver from a Python
script or IDE. The saved mission file remains the authoritative description.

```python
from dste_asset import Mission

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

The `dste_asset` package is the stable public import surface. The older
`asset_api` and `mission_runner` modules remain available for compatibility.

Load a source-neutral trajectory without coupling application code to a file
format:

```python
from dste_asset import load_trajectory

trajectory = load_trajectory("examples/trajectory_cr3bp_v1.yaml")
print(trajectory.document["model"]["type"])
print(len(trajectory.segments), len(trajectory.rows))
```

Run a family of mission configurations through the same API:

```python
from dste_asset import Mission, TradeCase, TradeStudy

cases = []
for name, target_y in (("low", -0.05), ("nominal", -0.03), ("high", -0.01)):
    mission = (
        Mission.create(
            model="earth_moon_cr3bp",
            seed="examples/trajectory_cr3bp_v1.yaml",
            segments=100,
        )
        .set_target_state([0.875, target_y, 0.0, -0.015, 0.035, 0.0])
        .set_position_bound(2.0)
        .add_objective("control", 1.0)
        .add_objective("seed_tracking", 0.02)
    )
    cases.append(TradeCase(name, mission))

results = TradeStudy(cases).run("runs/python_api_family")
```

Each case produces its own mission, solution, and report under the study
directory, plus a `trade_summary.json` file.

Methods that configure a mission return the same `Mission` object, so calls
can be chained. Unless noted otherwise, paths accept either a string or a
`pathlib.Path`.

## Mission lifecycle

### `Mission(specification=None)`

Create a builder from a mission-specification dictionary. If omitted (or an
empty dictionary is supplied), the builder starts with schema
`dste-asset-mission-v1`, an `earth_moon_cr3bp` model, one `main` phase with 100
segments, no target, and empty constraints and objective terms. A non-empty
dictionary is used as the specification; call `validate()` or `save()` to
check it against the mission schema.

### `Mission.create(*, model="earth_moon_cr3bp", seed=None, frame=None, segments=100, transcription="LGL7")`

Create a new mission with one `main` phase. This is the convenient entry point
for ordinary mission setup.

- `model`: one of `earth_moon_cr3bp`, `two_body`, `eppr`, or `nbody`.
- `seed`: optional path to the trajectory used as the initial guess. See
  [`use_seed`](#use_seedpath-formatdste-frame-none) for formats and frame
  handling.
- `frame`: optional non-empty frame name recorded in the model configuration.
  The common native frames are `cr3bp_rotating`, `inertial`, `eppr`, and
  `nbody`, corresponding to the models listed above. The adapter does not
  enforce a fixed list; choose a frame compatible with the model and seed.
- `segments`: integer count for the phase mesh; at least 2 is required.
- `transcription`: solver transcription name, defaulting to `LGL7`.

The created phase also sets `control_mode` to `HighestOrderSpline`.

### `Mission.from_file(path)`

Load a saved mission and return a builder for it. `.yaml` and `.yml` files are
read as YAML; other extensions are read as JSON. YAML requires PyYAML. The
loaded mission is validated, and its resolved file path is remembered so that
`dry_run()`, `solve()`, and `export_script()` can use it.

### `validate()`

Validate the in-memory specification and return the builder. This is useful
before exporting or running. It checks supported models and targets, required
model options, phase and boundary-state shapes, and continuation and path
constraint requirements. It does not replace checking that input data is
physically suitable for a particular mission.

### `save(path)`

Validate and write the mission, then remember the resolved output path. A
`.yaml` or `.yml` extension writes human-readable YAML; any other extension
writes JSON. Returns the resolved `Path`. YAML output requires PyYAML. Relative
seed paths are resolved relative to the saved mission file when it is loaded
for execution.

### `to_dict()`

Return a JSON-compatible copy of the current specification. Use this to
inspect or serialize the generated configuration without exposing the
builder's mutable internal dictionary.

### `dry_run()`

Validate and run the CLI's dry-run checks without starting optimization.
The mission must first be saved, and its configured seed file must exist. The
returned dictionary summarizes the mission path, seed path, model, phase
names, target, and `"dry_run": true`.

### `solve(output_dir=None, *, auto_plot=True, auto_export=True, smooth_samples=2000)`

Validate and solve the saved mission; returns the solver report as a Python
dictionary. The mission must have been saved and its seed file must exist.

- `output_dir`: optional string or `Path` for run artifacts. If omitted, the
  run directory is `<mission-name>_run` beside the mission file.
- `auto_plot`: whether to make comparison plots and a dense solution CSV.
  Applied only to seeds whose format is `dste`.
- `auto_export`: whether to export the optimized result to DSTE text format.
  Applied only to seeds whose format is `dste`.
- `smooth_samples`: non-negative integer number of samples for the dense plot
  output; default is 2000. It matters when automatic plotting is enabled.

The report includes a `pipeline_artifacts` mapping for files created by the
Python pipeline, such as the canonical seed CSV and (when enabled and
applicable) plots or a DSTE export. Missing files, invalid missions, and solver
errors are raised rather than returned as successful reports.

### `export_script(path)`

Write a conventional Python entry point that runs the saved mission with
`mission_runner.run_mission`. The mission must first be saved. `path` is the
output script path; the generated script writes its run to a `run` directory
beside that script. Returns the resolved script `Path`.

## Mission configuration methods

### `use_seed(path, format="dste", *, frame=None)`

Set the trajectory seed used as the solver's initial guess. `path` is a
string or `Path`; relative paths are interpreted relative to the mission file
when loaded. `format` identifies the input format: `dste` (default), `csv`,
`native_csv`, or `json`. CSV and JSON extensions are also recognized when the
format is left at its default. The input file must contain trajectory state
samples supported by the selected reader.

`frame` describes the seed's coordinates, not the model frame. For EPPR and
N-body models, use `"cr3bp"` (the default conversion source) when the seed is
in the standard DSTE CR3BP rotating frame, or `"model"` when it is already in
the model's native frame and must not be transformed. Other `seed_frame`
values are rejected by those adapters. For example:

```python
mission = (
    Mission.create(model="eppr", frame="eppr")
    .use_seed("eppr_seed.csv", format="csv", frame="model")
)
```

For non-ephemeris models, the seed frame is retained in the specification but
is not used for EPPR/N-body frame conversion.

### `set_frame(frame)`

Set `model.frame`, the coordinate frame selected for model interpretation.
The input must be a non-empty string. The API does not normalize or validate
custom frame names; use one supported by the chosen model and consistent with
the seed. This is distinct from the `frame` argument to `use_seed()`, which
sets the seed's `seed_frame`.

### `set_model_options(**options)`

Merge keyword arguments into `model.options`. Options supply constants and
configuration specific to a model. The API stores these values; model adapters
validate required fields when the mission is validated or solved.

| Model | Required options | Optional options |
| --- | --- | --- |
| `earth_moon_cr3bp` | None in `model.options`; gravitational constants and normalization are read from the seed metadata. | Adapter-specific options are not defined. |
| `two_body` | `mu_km3_s2` (central-body gravitational parameter in km^3/s^2), `lstar_km` (reference length in km). | None defined by the adapter. |
| `eppr` | `P1_name`, `P2_name` (SPICE body names); `P1_mu_km3_s2`, `P2_mu_km3_s2` (gravitational parameters in km^3/s^2); `lstar_km` (reference length in km); `epoch_jd0`, `epoch_jdf` (start and end Julian dates, with end later than start). | `ephemeris_samples` (integer, at least 2; default 3000), `spice_frame` (default `J2000`), `spice_kernels` (list of SPICE kernel paths), `active_alt_bodies` (`"All"` or a list of body names), `enable_j2` (boolean, default false). |
| `nbody` | `P1_name` (SPICE body name); `P1_mu_km3_s2` (gravitational parameter in km^3/s^2); `lstar_km` (reference length in km); `epoch_jd0`, `epoch_jdf` (start and end Julian dates, with end later than start). | `ephemeris_samples` (integer, at least 2; default 3000), `spice_frame` (default `J2000`), `spice_kernels` (list of SPICE kernel paths), `alternate_bodies` (list of body names), `enable_j2` (boolean, default false), `enable_p1_acc` (boolean, default true). |

Use physically meaningful positive gravitational parameters and reference
lengths. The current validators require the listed fields and enforce the
epoch ordering and minimum sample count, but do not range-check every numeric
model option. EPPR/N-body execution additionally requires `spiceypy`, the
ASSET Astro extensions, and the configured SPICE kernels.

### `set_target_state(state)`

Set the terminal target to an explicit model-frame state. `state` must be an
iterable of exactly six numeric values in position-then-velocity order:
`[x, y, z, vx, vy, vz]`. Values are converted to floats. Units and
normalization must match the model frame.

### `match_seed_terminal()`

Set the target type to `dste-terminal`, which uses the final state in the seed
as the terminal target. Use this when the optimized trajectory should arrive
at the seed's last state rather than a separately supplied state.

### `set_position_bound(bound_nd)`

Set a symmetric nondimensional position bound (`constraints.position_bound_nd`).
The value must be positive. It constrains the magnitude limit used by the
solver for position components.

### `set_control_limit(acceleration_m_s2)`

Set the componentwise maximum control acceleration in meters per second
squared (`constraints.control_bounds.component_max_m_s2`). The value must be
positive. This is a per-component limit, not a bound on total acceleration
magnitude.

### `add_objective(name, weight=1.0)`

Append a weighted objective term; repeated calls add additional terms. The
weight must be non-negative. Recognized names and aliases are:

| Name accepted by this method | Stored objective type | Purpose |
| --- | --- | --- |
| `control`, `control_effort` | `control_effort` | Penalize control effort. |
| `seed`, `seed_tracking` | `seed_deviation` | Penalize deviation from the seed trajectory. |
| `time` | `time_of_flight` | Penalize time of flight. |
| `fuel` | `fuel` | Penalize control magnitude as the configured fuel proxy. |

The method passes other names through as objective types, but this API does
not validate or guarantee solver support for unknown objective types. Prefer
the recognized names above.

### `set_dynamics_continuation(values=(0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0), *, on_failure="stop", min_step=1.0e-3, max_retries=8)`

Configure a sequence of dynamics perturbation scales. `0.0` starts with the
ideal dynamics and `1.0` enables the full configured perturbation model;
intermediate values ramp between them. The current CR3BP, EPPR, and N-body
adapters support this feature; the two-body adapter does not.

- `values`: iterable of at least two numbers, strictly increasing from exactly
  `0.0` to exactly `1.0`; every value must be in `[0.0, 1.0]`.
- `on_failure`: one of `"stop"`, `"raise"`, or
  `"retry_with_smaller_step"`. The retry policy attempts midpoint stages
  between the last successful and failed continuation values.
- `min_step`: positive minimum continuation step, default `0.001`.
- `max_retries`: integer of at least 1, default 8; maximum midpoint retries.

The values are converted to floats and written to the `continuation.dynamics`
mission section. Mission validation checks the schedule and policy.

### `set_phase(name="main", **settings)`

Create or update a phase with the given name. If a phase with that name
already exists, its settings are merged; otherwise a new phase is appended.
`settings` are written as phase fields, such as `segments`, `transcription`,
`control_mode`, `adaptive_mesh`, `time`, `initial_state`, or `final_state`.
Each phase requires a non-empty name; if `segments` is specified it must be
at least 2, and explicit initial/final states must each contain six values.
Other solver-specific settings must be supported by the selected adapter.

Example with an explicit initial state and free final time:

```python
mission.set_phase(
    "transfer",
    segments=80,
    initial_state=[1, 0, 0, 0, 1, 0],
    time={"free_final": True},
)
```

## Model and seed notes

A seed is an initial guess, not a guarantee of a feasible or optimized
solution. The trajectory's coordinates, units, and normalization must be
compatible with the selected model unless a supported frame conversion is
being applied. EPPR/N-body seeds in the native model frame should use
`use_seed(..., frame="model")` to avoid CR3BP-to-ephemeris conversion.

For an EPPR/N-body continuation study, the schedule can be set without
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

Each successful midpoint becomes the initial guess for the next retry.
The generated YAML remains editable and is the authoritative mission
specification; `export_script()` provides a conventional entry point for
custom Python workflows.
