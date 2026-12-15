# DSTE Metadata Sidecar

The DSTE text trajectory can be accompanied by an optional machine-readable
metadata sidecar:

```text
examples/dste_lunar_transfer.dste.txt
L1transfer_traj.dste.metadata.json
```

The project does not generate this sidecar. When supplied, the ASSET bridge
uses its `observed_bounds` to set the position envelope for a solve. Other
fields are informational and are not used by the solver. Sidecars can be
provided by an upstream producer or prepared separately; they are not required
for trajectory conversion or the versioned interchange format.

## Sidecar Contents

The bridge reads the six position extrema from `observed_bounds`:

```json
{
  "source": "examples/dste_lunar_transfer.dste.txt",
  "observed_not_solver_bounds": true,
  "observed_bounds": {
    "x_nd_min": 0.8233,
    "x_nd_max": 1.0365,
    "y_nd_min": -0.0887,
    "y_nd_max": 0.0634,
    "z_nd_min": -0.0100,
    "z_nd_max": 0.0087
  }
}
```

Observed bounds describe the completed trajectory; they are not solver-enforced
DSTE constraints. Do not present them as constraints unless DSTE actually
enforced them.

## Segmented trajectory interchange

The [trajectory interchange format](TRAJECTORY_INTERCHANGE_V1.md) and its
[JSON Schema](../schemas/dste-asset-trajectory-v1.schema.json) define a
separate versioned trajectory document, not a metadata sidecar.

## Automatic Discovery

`solve` and `run_mission.py` automatically search for metadata in this order:

1. `seed.metadata_path` in the mission file;
2. `<seed stem>.metadata.json`;
3. `<seed stem>.handoff.json`;
4. `dste_metadata.json` beside the seed.

For example:

```powershell
python .\run_mission.py `
  --mission .\mission_from_dste.yaml
```

will automatically use:

```text
L1transfer_traj.dste.metadata.json
```

when it is present.

When metadata is discovered, the ASSET report records the metadata file as
the position-bound source and disables automatic position-bound relaxation.
An infeasible target is reported as `terminal_target_missed` rather than
silently expanding beyond the observed DSTE envelope.
