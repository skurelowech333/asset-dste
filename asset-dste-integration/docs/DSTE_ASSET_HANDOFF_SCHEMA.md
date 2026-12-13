# Proposed DSTE-to-ASSET Handoff Schema

This schema is designed for a future DSTE export that can support
fuel-minimal ASSET optimization without requiring analysts to reconstruct
mission intent manually.

The export should be one versioned package with five separable layers:

```text
mission identity
  + coordinate/time/scaling metadata
  + dynamics and ephemeris definition
  + vehicle and propulsion model
  + phases, events, constraints, and objectives
  + trajectory seed samples
```

The trajectory is the initial guess. The remaining sections describe the
physical and mission context needed to formulate a new optimization.

## Recommended Package

```text
dste_handoff/
  manifest.json
  mission.json
  trajectory_seed.csv
  events.json
  constraints.json
  vehicle.json
  ephemeris/
    bodies.json
    *.bsp
```

For a self-contained transfer, `manifest.json` can point to all files and
include SHA-256 hashes. Large ephemeris files should remain external
artifacts with a URI and checksum.

## Manifest

```json
{
  "schema": "dste-asset-handoff",
  "schema_version": "1.0",
  "package_id": "earth_to_lLO_case_001",
  "created_utc": "2026-01-15T12:00:00Z",
  "producer": {
    "tool": "DSTE",
    "version": "REPLACE_WITH_DSTE_VERSION"
  },
  "files": {
    "mission": "mission.json",
    "trajectory_seed": "trajectory_seed.csv",
    "events": "events.json",
    "constraints": "constraints.json",
    "vehicle": "vehicle.json"
  },
  "integrity": {
    "algorithm": "sha256",
    "files": {}
  }
}
```

## Mission and Coordinate Definition

```json
{
  "mission_id": "earth_to_lLO_case_001",
  "mission_type": "low_energy_lunar_transfer",
  "epoch": {
    "start": "2030-01-01T00:00:00Z",
    "time_scale": "TDB",
    "duration_s": 1209600.0
  },
  "reference": {
    "frame": "EME2000",
    "origin": "Earth",
    "axes": "inertial",
    "position_units": "km",
    "velocity_units": "km/s",
    "time_units": "s",
    "state_order": ["x", "y", "z", "vx", "vy", "vz"]
  },
  "scaling": {
    "mode": "dimensional",
    "length_unit": "km",
    "time_unit": "s",
    "mass_unit": "kg",
    "acceleration_unit": "km/s2"
  }
}
```

Every state, control, event, and bound must identify whether it is
dimensional or nondimensional. A consumer must never infer units from column
names alone.

## Dynamics

```json
{
  "dynamics": {
    "model": "ephemeris_n_body",
    "bodies": ["Sun", "Earth", "Moon"],
    "gravity_parameters": {
      "Sun": {"mu_km3_s2": 132712440017.99},
      "Earth": {"mu_km3_s2": 398600.4418},
      "Moon": {"mu_km3_s2": 4902.800066}
    },
    "ephemeris": {
      "provider": "SPICE",
      "file": "ephemeris/DE440.bsp",
      "frame": "J2000",
      "aberration_correction": "NONE"
    },
    "relativity": false,
    "third_body_gravity": true
  }
}
```

The minimum model contract should identify the force model, all gravitational
parameters, ephemeris source and frame, epoch, and any rotating-frame
parameters. A CR3BP export should additionally include mass ratio, rotating
rate, primary/secondary identities, and characteristic length.

## Vehicle and Propulsion

```json
{
  "vehicle": {
    "initial_mass_kg": 1200.0,
    "dry_mass_kg": 850.0,
    "propellant_mass_kg": 350.0,
    "propulsion": {
      "type": "electric",
      "specific_impulse_s": 2200.0,
      "maximum_thrust_n": 0.5,
      "minimum_thrust_n": 0.0,
      "throttleable": true,
      "thrust_direction_frame": "inertial",
      "gimbal_limits_deg": null
    },
    "power": {
      "model": "constant",
      "maximum_power_w": 5000.0
    }
  }
}
```

This is the information required to form:

```text
m_dot = -||T|| / (Isp * g0)
a_thrust = T / m
```

If DSTE does not own vehicle design, these values can be references to a
vehicle-model file, but the package must identify the exact version used.

## Phases and Events

```json
{
  "phases": [
    {
      "name": "departure_burn",
      "type": "powered",
      "time_start_s": 0.0,
      "time_end_s": 86400.0,
      "seed_start_row": 0,
      "seed_end_row": 120,
      "active_controls": ["thrust_vector"],
      "continuity_group": "transfer_1"
    },
    {
      "name": "coast",
      "type": "coast",
      "time_start_s": 86400.0,
      "time_end_s": 1036800.0,
      "seed_start_row": 121,
      "seed_end_row": 850,
      "active_controls": [],
      "continuity_group": "transfer_1"
    }
  ],
  "events": [
    {
      "name": "lunar_arrival",
      "phase": "coast",
      "condition": "radius_from_body",
      "body": "Moon",
      "value_km": 100.0,
      "direction": "decreasing"
    }
  ]
}
```

Phase types should distinguish powered, coast, impulsive, and patched phases.
Events should use semantic conditions rather than only row indices.

## Constraints and Objective

```json
{
  "constraints": {
    "initial_state": {
      "indices": [0, 1, 2, 3, 4, 5],
      "values": "from_seed",
      "tolerance": [0, 0, 0, 0, 0, 0]
    },
    "terminal": [
      {
        "type": "position_velocity_match",
        "body": "Moon",
        "position_tolerance_km": 1.0,
        "velocity_tolerance_km_s": 0.001
      }
    ],
    "path": [
      {
        "type": "minimum_altitude",
        "body": "Earth",
        "value_km": 180.0
      },
      {
        "type": "control_norm",
        "maximum": 0.5,
        "units": "N"
      }
    ],
    "mass": {
      "minimum_final_mass_kg": 850.0
    }
  },
  "objective": {
    "primary": {
      "type": "maximize_final_mass"
    },
    "secondary": [
      {
        "type": "time_of_flight",
        "weight": 0.01
      },
      {
        "type": "seed_tracking",
        "weight": 0.1
      }
    ]
  }
}
```

The objective should be explicit even when DSTE only exports a preliminary
trajectory. If no optimization intent is available, use
`"type": "unspecified"` rather than silently assuming endpoint matching.

## Seed CSV

The seed file should have a machine-readable header and explicit units:

```csv
t_s,x_km,y_km,z_km,vx_km_s,vy_km_s,vz_km_s,m_kg,Tx_N,Ty_N,Tz_N
0.0,6578.1,0.0,0.0,0.0,7.8,0.0,1200.0,0.0,0.0,0.0
```

Required fields are time and six-state history. Mass and thrust are optional
only when the vehicle model and control seed are supplied elsewhere.

## Minimum Viable Version

For the first DSTE implementation, the highest-value fields are:

1. schema version and package manifest;
2. state order, units, frame, epoch, and time scale;
3. dynamics model and gravitational parameters;
4. phase and event definitions;
5. vehicle mass, thrust, and specific impulse;
6. terminal targets and path constraints; and
7. seed state/control history.

This contract would allow ASSET to formulate a fuel-minimal problem without
guessing vehicle properties, coordinate conventions, phase semantics, or
mission requirements from a trajectory file.

## Field Classification

The complete proposal is intentionally broader than the first interface
release. The fields should be classified as follows.

### Required v1 Fields

These fields are required for ASSET to interpret a seed without guessing:

```text
schema_version
mission_id
seed.file
seed.format
reference.frame
reference.state_order
reference.position_units
reference.velocity_units
reference.time_units
epoch or time_origin
dynamics.model
dynamics.parameters
phases[].name
phases[].seed_start_row
phases[].seed_end_row
target.type
```

For a dimensional fuel-minimal case, also require:

```text
reference.mass_units
vehicle_model.id or vehicle_model.parameter_set
vehicle.initial_mass
vehicle.dry_mass
vehicle.specific_impulse
vehicle.maximum_thrust
```

These fields define the meaning of the data and allow the ASSET adapter to
construct a reproducible problem.

### Optional v1 Fields

These fields improve fidelity but should not block a basic handoff:

```text
mission description
producer and DSTE version
phase labels and event names
terminal tolerances
state and control path bounds
initial control history
initial mass history
seed objective weights
preferred transcription and mesh settings
ephemeris file reference
vehicle power limits
thrust gimbal limits
file checksums
```

An optional field must have an explicit default or be marked
`"unspecified"`. The ASSET adapter must not silently invent mission intent.

### ASSET-Side Referenced Fields

These capabilities should remain implemented and versioned in ASSET rather
than duplicated in every DSTE export:

```text
ODE and vehicle model equations
propellant and mass-flow implementation
collocation and transcription methods
mesh-refinement algorithms
solver and derivative configuration
constraint enforcement
objective implementation
vehicle model library
ephemeris propagator
```

DSTE should reference these using stable identifiers:

```json
{
  "dynamics": {
    "model_id": "asset.cr3bp.rotating.v1"
  },
  "vehicle_model": {
    "model_id": "asset.electric_propulsion.v3",
    "parameter_set": "vehicle_case_07"
  }
}
```

This avoids two tools implementing subtly different versions of the same
physics.

### Future Extensions

These should be deferred until a representative mission requires them:

```text
ephemeris package management and automatic retrieval
power and thermal constraints
engine duty-cycle and minimum-impulse-bit models
multiple propulsion systems
flexible-body or attitude coupling
uncertainty and covariance handoff
event-condition libraries
optimization continuation schedules
trade-space sweep definitions
formal requirements traceability
```

The v1 contract should remain small enough that a DSTE author can export it
without constructing a duplicate ASSET configuration file.
