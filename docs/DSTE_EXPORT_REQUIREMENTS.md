# DSTE Export Requirements

The DSTE text trajectory contains header metadata and seven-column samples:
time, position, and velocity. The reader requires `GM1`, `GM2`, `lstar`, and
`regime` in the header, with the regime set to `P2;type=CR3BP`. Samples must
contain finite values and at least two strictly increasing times.

The [trajectory interchange format](TRAJECTORY_INTERCHANGE_V1.md) provides a
versioned YAML or JSON document for portable handoffs. The `convert-dste`
command converts a DSTE text export to this format and preserves available
metadata.

## Position envelope

For powered solves, the position bound is calculated from the seed trajectory
samples as the maximum absolute x, y, or z coordinate. It is an observed
envelope, not a DSTE solver-enforced constraint, and it may limit targets
outside the seed trajectory. The current solver does not automatically relax
this sample-derived bound.

The `solve --dry-run` summary reports a recommended bound with a 10% margin;
the powered solver uses the observed maximum without that margin.
