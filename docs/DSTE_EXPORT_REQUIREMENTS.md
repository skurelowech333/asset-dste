# DSTE Export for Automatic Handoff

The preferred handoff is a versioned trajectory document, such as
`dste-asset-trajectory-v1` in YAML or JSON. A separate metadata sidecar is no
longer needed for the observed position envelope: the ASSET bridge calculates
that envelope directly from the trajectory samples.

## Current Custom Parser

Until DSTE provides the versioned document natively, the repository includes
`tools/DsteMetadataExtractor.java`. It reads the DSTE trajectory and the DSTE
patch-points configuration file, then writes derived metadata for analysis:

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

The generated metadata remains an optional analysis artifact. It is not
required by the solver and is not used to configure position bounds.

## Position envelope

For every seed format, the solver computes:

```text
max(abs(x), abs(y), abs(z))
```

over all trajectory samples. The resulting value is used as the initial
observed position bound and is recorded in the report with
`position_bound_source: trajectory_samples`. This is an observed envelope,
not a claim that DSTE enforced the bound.
