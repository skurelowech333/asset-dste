# DSTE Input Contract

This document separates what the bridge assumes about a DSTE export today from
what DSTE should provide for a reliable, versioned DSTE-ASSET handoff.

The bridge does not launch DSTE or validate the physical quality of a DSTE
trajectory. It validates the file contract, converts the seed into ASSET's
normalized row format, and reports the assumptions used.

## Current DSTE Export Assumptions

The current text-file reader assumes all of the following:

- The file is a DSTE integrated-trajectory export.
- The header contains `GM1`, `GM2`, `lstar`, and `regime`.
- `regime` is `P2;type=CR3BP`.
- Every trajectory row contains exactly seven values:
  `t, x, y, z, vx, vy, vz`.
- Time is finite and strictly increasing.
- State values are finite.
- State values use the DSTE CR3BP rotating frame.
- Time, position, and velocity are nondimensional.
- `GM1` and `GM2` are in `km^3/s^2`.
- `lstar` is in kilometers.
- The state order is:
  `x, y, z, vx, vy, vz`.

The reader may also preserve these header values when present:

- `rP2`;
- `JC`; and
- other header key/value pairs.

The current text format does not provide enough information to identify body
names, an absolute epoch, a time scale, controls, mass, or trajectory arc
boundaries. The bridge does not infer those values from `GM1` and `GM2`.

## What the Bridge Derives

For a valid CR3BP export, the bridge derives:

- `tstar` from `lstar`, `GM1`, and `GM2`;
- `vstar` from `lstar / tstar`;
- the observed position envelope from the trajectory samples;
- sample count and time range; and
- state envelopes and other run diagnostics.

The observed position envelope is calculated as:

```text
max(abs(x), abs(y), abs(z))
```

It is an observed property of the input trajectory, not a DSTE-enforced
constraint. No metadata sidecar is required for this calculation.

## Required DSTE Information

For the current CR3BP bridge, DSTE must provide:

| Information | Required representation |
|---|---|
| Format identifier | A stable export/version identifier |
| Dynamics regime | Explicit CR3BP regime, not only an opaque display label |
| State order | Explicit declaration of `x, y, z, vx, vy, vz` |
| Frame | Explicit CR3BP rotating-frame identifier |
| Units | Explicit time, position, and velocity units |
| Normalization | `lstar`, `tstar`, and `vstar`, or an explicit derivation convention |
| Primary body | Name and `mu` |
| Secondary body | Name and `mu` |
| Samples | At least two finite samples with strictly increasing time |

The current bridge can derive some normalization values from the existing
header, but receiving them explicitly is preferred because it removes a
hidden convention.

## Preferred Versioned Export

The preferred DSTE output is a YAML or JSON document conforming to
`dste-asset-trajectory-v1`:

```yaml
schema: dste-asset-trajectory-v1
source:
  tool: DSTE
  tool_version: "1.0"
  export_id: lunar-transfer-001
model:
  type: earth_moon_cr3bp
  frame: CR3BP rotating
  epoch:
    value: null
    scale: relative
  units:
    time: nondimensional
    position: nondimensional
    velocity: nondimensional
  normalization:
    type: nondimensional
    lstar: 384400.0
    tstar: 375190.0
    vstar: 1.0245
  bodies:
    primary:
      name: Earth
      mu_km3_s2: 398600.4418
    secondary:
      name: Moon
      mu_km3_s2: 4902.801
  dynamics:
    type: cr3bp
segments:
  - id: transfer
    state_order: [x, y, z, vx, vy, vz]
    samples:
      - t: 0.0
        state: [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
      - t: 1.0
        state: [0.9, 0.1, 0.0, -0.1, 0.9, 0.0]
```

The formal schema is:

```text
schemas/dste-asset-trajectory-v1.schema.json
```

YAML is preferred for human review. JSON is supported for language-neutral
automation.

## Information Needed for Full Handoff

The following information is needed from DSTE to remove assumptions from the
bridge:

### Identity and provenance

- DSTE version.
- Export format version.
- Unique export identifier.
- Source mission or configuration identifier.
- Whether the file represents a seed, a converged DSTE trajectory, or a
  visualization-only history.

### Physical model

- Primary and secondary body names.
- Gravitational parameters and units.
- Active bodies.
- Dynamics model and fidelity.
- Reference frame and frame origin.
- Coordinate convention and axis orientation.
- Normalization constants and the exact convention used to derive them.

### Time

- Absolute epoch when available.
- Time scale, such as UTC, TDB, or ET.
- Whether sample time is absolute or relative.
- Time units and normalization.

### Segments and events

- Segment identifiers and ordering.
- Whether time is continuous at each boundary.
- Whether position, velocity, or mass may jump.
- Maneuver or patch-point records.
- Delta-v and event timing when applicable.
- Any frame or dynamics-model change between segments.

### Optional state data

- Controls and control order.
- Control units and frame.
- Mass state and mass units.
- Additional state components.
- Covariance or uncertainty data, if available.

## Acceptance Criteria

A DSTE export is ready for automatic handoff when:

1. A consumer can identify the schema and reject unsupported versions.
2. A consumer can reconstruct the frame, units, epoch, bodies, dynamics, and
   normalization without reading a separate configuration file.
3. The trajectory can contain multiple segments without losing boundary
   semantics.
4. Missing optional data is explicit rather than silently guessed.
5. The export passes the formal JSON Schema and semantic checks.
6. The same export produces equivalent normalized input in Python, Java, and
   C++ consumers.
7. The DSTE-to-ASSET run report records the source and all derived values.

Until these requirements are available from DSTE, the bridge will continue to
support the existing CR3BP text export using the assumptions in this document
and will reject ambiguous or incompatible versioned inputs.
