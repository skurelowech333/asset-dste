# DSTE-ASSET Trajectory Interchange v1

The versioned interchange document is `dste-asset-trajectory-v1`. YAML is the
preferred authoring format because it is easy to review and edit. JSON is also
supported as an equivalent serialization for automation and cross-language
integrations. The format can be produced or consumed across languages; the support described
below refers specifically to this repository's Python bridge.
The [Draft 7 JSON Schema](../schemas/dste-asset-trajectory-v1.schema.json)
describes the JSON representation and can also validate YAML after parsing it
into JSON-compatible data. Editors can associate it with trajectory files.

## Contract

```yaml
schema: dste-asset-trajectory-v1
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
metadata:
  source: DSTE
segments:
  - id: outbound
    state_order: [x, y, z, vx, vy, vz]
    samples:
      - t: 0.0
        state: [1, 0, 0, 0, 1, 0]
      - t: 1.0
        state: [0.9, 0.1, 0, -0.1, 0.9, 0]
```

`model.type` and `model.frame` are required. Epoch, units, normalization, body
parameters, and dynamics type are validated when present; DSTE exports that
lack those fields remain readable. New producers should include all available
metadata. Each segment has at least two samples. Sample times must be finite
and strictly increasing within and across segments.
States always contain six values in the declared order. Optional controls
contain three values in `["ux", "uy", "uz"]` order.

Each segment may declare `continuity_to_next` for `time`, `position`,
`velocity`, and `mass`. Each value is `continuous`, `jump_allowed`, or
`not_applicable`. Defaults are `continuous`, so discontinuous arcs must declare
their allowed jumps explicitly.

The schema checks structure and types, not time ordering or actual boundary
continuity. The Python reader checks times within segments, and flattening
also checks times across segments; it does not verify the continuity claims.
Consumers must check finite values and boundary continuity separately, using
appropriate tolerances. JSON Schema `default` values are annotations and are
not automatically inserted by validators.

## Bridge capability matrix

This is a snapshot of the Python bridge, not a guarantee that every field in
the interchange contract affects an ASSET solve. **Used** means the bridge
consumes the field for the stated purpose; **partial** means it is accepted or
preserved but is not fully applied; **not supported** means the solver cannot
currently represent the capability. The Python reader performs its own
validation; it does not automatically run the JSON Schema validator. The two
validators do not check every field identically.

| Capability | Status | Current behavior and remaining work |
|---|---|---|
| `metadata` and `metadata.source` | Partial | Top-level metadata is retained by `to_rows()`. For `source: DSTE trajectory header`, the bridge maps body gravitational parameters, `lstar`, and available `rP2`, `JC`, and `regime` into the solver metadata path. Other source values do not trigger this mapping or select a solver. |
| `sample.state` and time | Used | Six state values and sample time are validated and converted to rows. Times must increase within each segment and globally when flattened. |
| `sample.control` | Partial | Three values are validated and included in rows; `write_csv()` writes control columns when the first row has controls. The ASSET guess construction does not correctly arrange embedded controls, and frame conversion can discard them. Do not rely on embedded controls for a solve until that path is implemented and tested. |
| `control_order` | Used for validation | If present, it must be `["ux", "uy", "uz"]`; it does not enable control propagation to ASSET. |
| `model.normalization` | Partial | Nondimensional `lstar`, `tstar`, and `vstar` are checked for positive finite values. For DSTE-header-derived documents, `lstar` is mapped to solver metadata; CR3BP recomputes `tstar` from `lstar`, `GM1`, and `GM2`, and does not use the supplied `tstar` or `vstar`. Extra fields such as `source` are not interpreted. |
| `model.bodies.primary` and `secondary` | Partial | Names and gravitational parameters are validated when present. For DSTE-header-derived documents, gravitational parameters are mapped into the CR3BP metadata path; names do not select bodies. |
| `model.dynamics.type` | Partial | The supported type value is validated but does not choose the solver adapter; the mission model does. |
| `model.epoch` | Partial | The epoch shape and relative/non-relative value requirement are validated and retained in the document, but the epoch is not propagated to ASSET. EPPR/N-body epochs must be configured in the mission model. |
| `model.units` | Partial | Time, position, and velocity unit strings are validated and retained in the document, but no unit conversion or compatibility check is performed. Input values must already match the selected model's units and normalization. |
| `model.type` and `model.frame` | Partial | Required by the reader, but do not select the mission model or configure frame conversion. Configure the model and seed frame in the mission separately. |
| `bodies.active` and `segment.dynamics` | Not applied | These are extra fields, not defined or type-validated by the current schema or Python validator. They are retained in the validated document but not used to select active bodies or per-segment dynamics. |
| `continuity_to_next` | Partial | Declarations are validated and retained in the document, but actual boundary continuity is not checked or enforced. Flattening discards boundary semantics. |
| Multiple discontinuous segments | Not supported | The format can describe jumps, but `to_rows()` flattens segments and requires globally increasing time. Jumps are not modeled as burns, events, or phase boundaries. |
| Mass | Not supported | A `mass` unit can be carried as an extra units field, and continuity can be declared for mass, but samples have only six state components. Mass dynamics, controls, and discontinuities are not implemented by the CR3BP adapter. |
| Epoch-based time conversion | Not supported | The bridge does not convert UTC, TDB, or ET from the trajectory document into model time. |

Preservation in the validated interchange document is not the same as
propagation into the solver: `to_rows()` returns metadata and flattened sample
rows, not the complete model or segment descriptions. Additional sample fields
are not retained by normalization. Future work should explicitly map and test
the fields marked partial before treating them as solver inputs.

## Converting a DSTE export

The current DSTE text export provides the CR3BP regime, gravitational
parameters, length normalization, and optional Jacobi/radius metadata. It
does not provide an absolute epoch, body names, controls, mass, or arc
boundaries. The converter preserves the available fields and leaves the
others null or unspecified:

```powershell
python dste_asset_cli.py convert-dste `
  examples/dste_lunar_transfer.dste.txt `
  --output examples/trajectory_cr3bp_v1.yaml `
  --primary-name Earth `
  --secondary-name Moon
```

Body names are optional because they cannot be proven from `GM1` and `GM2`
alone. The converter derives `tstar` and `vstar` from `lstar`, `GM1`, and
`GM2` using the CR3BP normalization convention and records that provenance.

The converted trajectory can be plotted without an ASSET solve:

```powershell
python dste_asset_cli.py plot-trajectory `
  examples/trajectory_cr3bp_v1.yaml `
  --output-dir runs/trajectory_reader_example
```

This writes `trajectory_reader_output.png` with 3-D and planar projections.

The current solver accepts a flattened trajectory. Segment boundaries are
preserved in the interchange document so a future DSTE binding can represent
discontinuous arcs without changing the file format.

## Compatibility

The existing seven-column JSON list and CSV/DSTE inputs remain supported.
They are legacy inputs and do not provide enough metadata for a portable
handoff. New integrations should emit this versioned document and reject
unknown schema versions rather than guessing.

Use `seed.format: yaml` or a `.yaml`/`.yml` file extension in a mission to
select the versioned YAML reader. YAML is loaded with `safe_load`.
