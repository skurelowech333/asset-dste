# Representative Optimization Examples

This index includes only cases that are reasonable to present at the current
stage: converged solver status, clear mission interpretation, and documented
input data.

## Included Cases

### DSTE-Terminal Transcription

See `optimization_dste_terminal.md`.

This is the interface and transcription baseline. It is expected to remain
close to the DSTE seed.

### User-Defined CR3BP Transfer

See `optimization_cr3bp_transfer.md`.

This is the strongest mission-optimization example: a user-defined terminal
state, converged LGL7 solve, and measurable deviation from DSTE.

## Not Included Yet

The following remain in the repository as development examples but are not
included in the representative documentation:

- two-body rendezvous using a CR3BP DSTE seed;
- waypoint and generic path-constraint case;
- native two-body seed case;
- circular-orbit raise;
- fuel-proxy optimization; and
- multiphase seed-tracked case.

The two-body rendezvous will be promoted only after a comparable
dynamically consistent two-body DSTE output or native two-body DSTE seed is
available. The orbit-raise and fuel-proxy cases require continuation or
improved seeds. The other cases need a post-status-change rerun and clearer
convergence evidence before being promoted.

## Acceptance Check

An example should show both:

```json
{
  "solver_converged": true,
  "solver_flags": ["ConvergenceFlags.CONVERGED"]
}
```

and a mission interpretation that is physically and numerically defensible.
