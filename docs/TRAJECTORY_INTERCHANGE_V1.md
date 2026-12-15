# DSTE-ASSET Trajectory Interchange v1

The versioned interchange document is `dste-asset-trajectory-v1`. YAML is the
preferred authoring format because it is easy to review and edit. JSON is also
supported as an equivalent serialization for automation and cross-language
integrations. DSTE, Java, Python, and C++ can produce or consume either format.

## Contract

```yaml
schema: dste-asset-trajectory-v1
model:
  type: earth_moon_cr3bp
  frame: CR3BP rotating
  units:
    time: nondimensional
    position: nondimensional
    velocity: nondimensional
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

`model.type`, `model.frame`, and time/position/velocity units are mandatory.
Each segment has at least two samples. Sample times must be finite and
strictly increasing within and across segments. States always contain six
values in the declared order. Optional controls contain three values in
`["ux", "uy", "uz"]` order.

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
