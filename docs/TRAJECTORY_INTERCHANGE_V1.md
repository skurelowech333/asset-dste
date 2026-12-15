# DSTE-ASSET Trajectory Interchange v1

The versioned interchange document is `dste-asset-trajectory-v1`. YAML is the
preferred authoring format because it is easy to review and edit. JSON is also
supported as an equivalent serialization for automation and cross-language
integrations. DSTE, Java, Python, and C++ can produce or consume either format.
The machine-readable validation schema is
`schemas/dste-asset-trajectory-v1.schema.json` and uses JSON Schema
Draft 2020-12, which has validators available for all of those languages.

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

## Implementation TODOs

The following work is required before the bridge should claim full support for
the optional contract fields:

- [ ] Run the formal JSON Schema validator from the CLI and Python API, with
  clear structural versus semantic validation errors.
- [ ] Add pre-solve unit and reference-frame compatibility checks, including
  explicit dimensional-to-normalized conversion or a clear rejection.
- [ ] Propagate epoch, normalization, body, and dynamics metadata into mission
  model construction instead of relying on separate mission settings.
- [ ] Preserve embedded controls through YAML/JSON normalization and verify
  that ASSET receives them in the expected control ordering and frame.
- [ ] Implement segment-aware solving with continuity checks, ASSET phase links,
  and explicit maneuver/jump handling.
- [ ] Define mass-state support or reject mass-bearing trajectories with an
  actionable validation error.
- [ ] Add regression tests comparing DSTE, YAML, and JSON inputs at the
  normalized-row and solved-result levels.

## Compatibility

The existing seven-column JSON list and CSV/DSTE inputs remain supported.
They are legacy inputs and do not provide enough metadata for a portable
handoff. New integrations should emit this versioned document and reject
unknown schema versions rather than guessing.

Use `seed.format: yaml` or a `.yaml`/`.yml` file extension in a mission to
select the versioned YAML reader. YAML is loaded with `safe_load`.
