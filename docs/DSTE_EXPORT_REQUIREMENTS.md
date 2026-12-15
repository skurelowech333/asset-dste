# Proposed DSTE Export for Automatic Handoff

The preferred future DSTE output is a trajectory plus a machine-readable
sidecar:

```text
examples/dste_lunar_transfer.dste.txt
L1transfer_traj.dste.metadata.json
```

The sidecar would remove the need for users to run a separate metadata
extraction step. The sidecar currently used in this repository is not a
native DSTE export; it was produced by our custom parser.

## Current Custom Parser

Until DSTE provides this sidecar natively, the repository includes
`tools/DsteMetadataExtractor.java`. It reads the DSTE trajectory and the DSTE
patch-points configuration file, then writes the derived metadata:

```powershell
javac .\tools\DsteMetadataExtractor.java
java -cp .\tools DsteMetadataExtractor `
  .\examples/dste_lunar_transfer.dste.txt `
  ".\2026 DSTE Download\dste\missionplans\patchpointsconfigfile.json" `
  .\dste_metadata.json
```

This custom parser collects trajectory statistics for the integration:

- sample count and time range;
- `GM1`, `GM2`, `lstar`, and `rP2`;
- observed position, radius, and velocity envelopes;
- Jacobi statistics; and
- configuration tolerances copied from the supplied DSTE JSON.

The parser labels observed bounds as inferred from the completed trajectory.
It does not claim that those bounds were enforced by DSTE.

The generated `dste_metadata.json` is therefore a bridge artifact created by
this project. It should not be described as a DSTE-native output.

## Sidecar Contents

The current ASSET bridge can consume a metadata file containing:

```json
{
  "source": "examples/dste_lunar_transfer.dste.txt",
  "format": "DSTE Integrated Trajectory File",
  "regime": "P2;type=CR3BP",
  "metadata_source": "trajectory_header",
  "statistics_semantics": "DSTE-compatible observed trajectory statistics",
  "observed_not_solver_bounds": true,
  "sample_count": 7752,
  "time_start_nd": 0.0,
  "time_end_nd": 7.750563929791,
  "system_constants": {
    "GM1": 398600.4418,
    "GM2": 4902.801,
    "lstar": 384400.0,
    "rP2": 0.0045
  },
  "observed_bounds": {
    "x_nd_min": 0.8233,
    "x_nd_max": 1.0365,
    "y_nd_min": -0.0887,
    "y_nd_max": 0.0634,
    "z_nd_min": -0.0100,
    "z_nd_max": 0.0087,
    "radius_nd_min": 0.8234,
    "radius_nd_max": 1.0366
  },
  "configuration_tolerances": {
    "source": "patchpointsconfigfile.json",
    "values": {
      "tolerance": 1.0e-12,
      "levelOneTolerance": 1.0e-6,
      "levelTwoTolerance": 1.0e-5
    }
  }
}
```

Observed bounds must be labeled as inferred from the completed trajectory.
They must not be represented as solver-enforced DSTE constraints unless DSTE
actually enforced them.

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
