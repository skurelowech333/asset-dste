# DSTE Export Requirements

The DSTE text trajectory contains header metadata and seven-column samples:
time, position, and velocity. The reader requires `GM1`, `GM2`, `lstar`, and
`regime` in the header, with the regime set to `P2;type=CR3BP`. Samples must
contain finite values and at least two strictly increasing times.

## DSTE expectations and assumptions

The bridge treats DSTE as the **seed and reference-state provider**:

- DSTE must export an integrated trajectory in text form.
- DSTE provides the state history, CR3BP gravitational parameters, length
  normalization, and CR3BP regime metadata.
- The trajectory is assumed to be in one consistent rotating-frame, normalized
  coordinate system. The bridge does not perform epoch, frame, or unit
  conversion for native DSTE text exports.
- Row times are assumed to be nondimensional and strictly increasing.
- The final seed state is available for mission generation, and
  `dste-terminal` means "target this state."

DSTE is not expected to provide, and the native seven-column format does not
currently represent:

- mission target or objective;
- phase layout, transcription, or continuation schedule;
- state or control bounds;
- control history or mass history;
- absolute epoch or calendar date;
- body names or an explicit reference-frame definition;
- maneuver locations or discontinuous segment boundaries; or
- a certified flight-ready solution for the generated ASSET mission.

The export is a reference seed, not a command to ASSET to reproduce DSTE
exactly. A target, objective, model, constraints, and bounds must come from
the mission file or Python API. This is also not a generic DSTE launch or
editing interface: DSTE remains licensed, desktop software, and this
repository only reads and writes file-compatible trajectories.

## ASSET responsibilities

For a valid DSTE seed, ASSET is expected to:

- map the seed rows onto the selected mission model and phase;
- honor the mission target, bounds, constraints, objective, and continuation
  settings;
- report solver convergence and numerical residuals; and
- write separate solution, report, and optional export artifacts.

A converged or low-residual result is only a numerical result. ASSET does not
validate DSTE provenance, operational feasibility, vehicle constraints,
collision avoidance, propellant depletion, or flight-readiness. The mission
designer must confirm that model constants, normalization, units, frames,
bounds, and objectives match the intended problem.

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
