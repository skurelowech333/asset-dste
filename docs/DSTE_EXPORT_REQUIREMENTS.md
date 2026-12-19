# DSTE Export for Automatic Handoff

The preferred handoff is a versioned trajectory document, such as
`dste-asset-trajectory-v1` in YAML or JSON. A separate metadata sidecar is no
longer needed for the observed position envelope: the ASSET bridge calculates
that envelope directly from the trajectory samples.

## Current Legacy Text Export

Until DSTE provides the versioned document natively, the bridge reads legacy
integrated-trajectory text exports. Inspect the export with:

```powershell
python .\dste_asset_cli.py inspect `
  .\examples/dste_lunar_transfer.dste.txt
```

The inspection reports metadata and trajectory statistics. It does not
claim that observed bounds were enforced by DSTE, and it is not required for
the normal mission-generation pipeline.

## Position envelope

For every seed format, the solver computes:

```text
max(abs(x), abs(y), abs(z))
```

over all trajectory samples. The resulting value is used as the initial
observed position bound and is recorded in the report with
`position_bound_source: trajectory_samples`. This is an observed envelope,
not a claim that DSTE enforced the bound.
