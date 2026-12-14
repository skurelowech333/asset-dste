# Current Schema Requirements

This document describes only the schema implemented by the current
DSTE-to-ASSET adapter. It is intentionally smaller than the future handoff
proposal in `DSTE_ASSET_HANDOFF_SCHEMA.md`.

Mission files may be written as JSON, YAML, or YML. JSON requires no optional
dependency. YAML files require PyYAML:

```powershell
pip install pyyaml
```

## Mission JSON

The current mission file requires:

```json
{
  "schema": "dste-asset-mission-v1",
  "model": {},
  "phases": [],
  "target": {}
}
```

### Model

Supported model types are:

```text
earth_moon_cr3bp
two_body
```

The current state and control ordering is:

```text
state:   [x, y, z, vx, vy, vz]
control: [ux, uy, uz]
```

For an Earth--Moon CR3BP mission:

```json
{
  "model": {
    "type": "earth_moon_cr3bp",
    "state": ["x", "y", "z", "vx", "vy", "vz"],
    "controls": ["ux", "uy", "uz"]
  }
}
```

For a two-body mission, include the current scaling options:

```json
{
  "model": {
    "type": "two_body",
    "state": ["x", "y", "z", "vx", "vy", "vz"],
    "controls": ["ux", "uy", "uz"],
    "options": {
      "mu_km3_s2": 398600.4418,
      "lstar_km": 384400.0
    }
  }
}
```

### Phases

At least one phase is required. Each phase requires a name and should define
the number of segments:

```json
{
  "phases": [
    {
      "name": "optimized_transfer",
      "segments": 100,
      "transcription": "LGL7",
      "control_mode": "HighestOrderSpline"
    }
  ]
}
```

Supported transcription values are:

```text
LGL3
LGL5
LGL7
```

Supported control modes are:

```text
FirstOrderSpline
HighestOrderSpline
BlockConstant
```

Optional current phase fields include:

```text
adaptive_mesh
end_fraction
initial_state
final_state
time.free_final
```

`initial_state` and `final_state` contain six state values. `end_fraction`
defines the phase boundary as a fraction of the seed time interval.

### Targets

Supported target types are:

```text
none
dste-terminal
user-state
circular-orbit
lunar-circular-orbit
```

A user-defined target requires six values:

```json
{
  "target": {
    "type": "user-state",
    "options": {
      "state": [0.875, -0.03, 0.0, -0.015, 0.035, 0.0]
    }
  }
}
```

A circular-orbit target requires a positive nondimensional radius:

```json
{
  "target": {
    "type": "circular-orbit",
    "options": {
      "radius_nd": 1.05
    }
  }
}
```

### Constraints

Current constraint fields are optional:

```json
{
  "constraints": {
    "control_bounds": {
      "component_max_m_s2": 0.01
    },
    "position_bound_nd": 2.0,
    "path": [
      {
        "type": "state_box",
        "indices": [2],
        "lower": [-0.15],
        "upper": [0.15]
      }
    ]
  }
}
```

Supported path constraint types are:

```text
state_box
control_box
```

Each path constraint requires `indices`, `lower`, and `upper` arrays of equal
length.

### Objectives

The current objective is a list of weighted terms:

```json
{
  "objective": {
    "terms": [
      {
        "type": "control_effort",
        "weight": 1.0
      },
      {
        "type": "seed_deviation",
        "weight": 0.02
      }
    ]
  }
}
```

Currently recognized objective terms are:

```text
control_effort
seed_deviation
seed_tracking
time
time_of_flight
fuel
control_norm
```

The current `fuel` and `control_norm` terms are smoothed control-norm
proxies. They are not mass-depletion fuel optimization.

## Seed Inputs

### DSTE Seed

The current DSTE reader requires:

```text
GM1=<value>
GM2=<value>
lstar=<value>
regime=P2;TYPE=CR3BP
```

Trajectory rows must contain exactly seven values:

```text
t x y z vx vy vz
```

Time must be finite, strictly increasing, and contain at least two rows.

### Native CSV Seed

Native CSV files require these exact columns:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

### Native JSON Seed

JSON seeds may be either:

```json
{
  "trajectory": [
    {
      "t_nd": 0.0,
      "x_nd": 1.0,
      "y_nd": 0.0,
      "z_nd": 0.0,
      "vx_nd": 0.0,
      "vy_nd": 1.0,
      "vz_nd": 0.0
    }
  ]
}
```

or a direct list of seven-value arrays:

```json
{
  "trajectory": [[0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0]]
}
```

## Mission-Centered Seed Reference

The single-file pipeline requires `seed.path`:

```json
{
  "seed": {
    "path": "../data/L1transfer_traj.dste.txt",
    "format": "dste"
  }
}
```

Supported format values are:

```text
dste
csv
native_csv
json
native_json
```

Relative paths are resolved relative to the mission JSON file.

## DSTE-Supplied Versus User-Supplied Data

The current workflow has two inputs. DSTE supplies the trajectory seed and
its immediate interpretation. The user supplies the optimization problem
that ASSET should solve.

### Current Metadata Provenance

The observed trajectory statistics used for optional position-bound handling
were not originally exported by DSTE as a sidecar. This project created a
custom parser, `tools/DsteMetadataExtractor.java`, to read the DSTE trajectory and
the DSTE patch-points configuration JSON and write `dste_metadata.json`.

That file is a derived integration artifact. It must be distinguished from
metadata natively exported by DSTE. The long-term recommendation is for DSTE
to write the equivalent metadata beside the trajectory during export.

### Comes From DSTE

For a DSTE seed, the current reader obtains:

| Data | Current source | Purpose |
|---|---|---|
| Time history | DSTE trajectory rows | Initial guess time grid |
| Six-state history | DSTE trajectory rows | Initial guess for ASSET |
| `GM1` and `GM2` | DSTE metadata | CR3BP gravitational parameters |
| `lstar` | DSTE metadata | Characteristic length/scaling |
| `regime` | DSTE metadata | Confirms supported CR3BP interpretation |
| Row ordering | DSTE file order | State/time interpolation |

The DSTE file does not currently provide the complete ASSET mission
definition. In particular, the current reader does not obtain objectives,
path constraints, vehicle mass, propulsion properties, or semantic events
from the DSTE file.

### User Must Provide

The mission JSON supplies:

| Data | Required? | Purpose |
|---|---|---|
| `seed.path` and `seed.format` | Mission-centered workflow | Selects the DSTE seed |
| `model.type` | Yes | Selects CR3BP or two-body adapter |
| `phases` | Yes | Defines phase names, mesh, and transcription |
| `target.type` | Yes | Defines the terminal mission requirement |
| Target options | Target-dependent | Supplies user state or orbit radius |
| Path constraints | Optional | Adds state/control bounds |
| Control bounds | Optional | Limits powered controls |
| Objective terms | Optional | Selects effort, tracking, time, or proxy fuel |
| Continuation settings | Optional | Defines staged target/objective behavior |

For a two-body mission, the user must also provide:

```text
model.options.mu_km3_s2
model.options.lstar_km
```

For a native CSV or JSON seed, the user supplies the complete seed file
because there is no DSTE metadata source.

### Minimal User Mission Around a DSTE Seed

The smallest useful mission JSON for an endpoint-preserving handoff is:

```json
{
  "schema": "dste-asset-mission-v1",
  "seed": {
    "path": "../data/L1transfer_traj.dste.txt",
    "format": "dste"
  },
  "model": {
    "type": "earth_moon_cr3bp"
  },
  "phases": [
    {
      "name": "transfer",
      "segments": 50
    }
  ],
  "target": {
    "type": "dste-terminal"
  }
}
```

For an actual mission optimization, the user changes only the mission
intent, for example:

```json
{
  "target": {
    "type": "user-state",
    "options": {
      "state": [0.875, -0.03, 0.0, -0.015, 0.035, 0.0]
    }
  },
  "objective": {
    "terms": [
      {
        "type": "control_effort",
        "weight": 1.0
      },
      {
        "type": "seed_deviation",
        "weight": 0.02
      }
    ]
  }
}
```

The DSTE trajectory remains unchanged; the user changes the target and
objective that ASSET must satisfy.

## Current Limitations

The current schema does not yet encode:

- vehicle mass or propellant depletion;
- specific impulse or engine models;
- ephemeris files;
- attitude or thrust-gimbal constraints;
- covariance or uncertainty;
- formal event-condition libraries; or
- a physically validated fuel-minimal objective.

Those are future extensions, not current requirements.
