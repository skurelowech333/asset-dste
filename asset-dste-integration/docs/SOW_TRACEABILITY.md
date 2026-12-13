# DSTE-ASSET Investigation SOW Traceability

This matrix connects the work completed in this repository to the SOW
objectives, quarterly milestones, key performance parameters, and TRL
direction.

## Technical Objectives

| SOW objective | Evidence in this effort | Status |
|---|---|---|
| Establish DSTE/ASSET interface requirements and data structures | DSTE parser, canonical seven-column seed representation, mission JSON schema, ASSET CSV/DSTE export | Demonstrated |
| Build a preliminary interface and API | `dste_asset_cli.py`, `asset_mission_adapter.py`, model factories, mission validation | Demonstrated |
| Test and complete interface V&V | Seven automated tests, converged user-defined CR3BP and two-body rendezvous cases, solver convergence reporting, path/boundary constraint checks | Partially demonstrated |
| Document end-to-end working examples | Six-slide Beamer briefing, investigation paper, mission JSON examples, plots, animated comparisons | Demonstrated |

## Quarterly Milestones

### Months 1-3: Understand Needs

Completed or advanced:

- DSTE file metadata and trajectory data flow were characterized.
- The handoff state ordering and normalized units were made explicit.
- ASSET Python bindings and source APIs were examined directly.
- The architecture was separated into ingestion, model, mission, and solve layers.

Evidence:

- `dste_asset_cli.py`
- `mission_config.py`
- externally installed ASSET runtime
- `docs/dste_asset_investigation_paper.pdf`

### Months 4-6: Preliminary Interface

Completed or advanced:

- DSTE trajectories can be passed to ASSET for powered optimization.
- ASSET phases can be linked with `addForwardLinkEqualCon`.
- LGL3/LGL5/LGL7 transcription, control modes, and adaptive mesh settings are exposed.
- ASSET state histories can be exported back to DSTE-compatible text files.

Evidence:

- `asset_mission_adapter.py`
- `multiphase_high_fidelity.csv`
- `export-dste` CLI command
- `plots_cr3bp_optimized_final`

### Months 7-9: Interface V&V

Completed or advanced:

- Mission-defined state and control path constraints are supported.
- Explicit phase boundary states and user-defined terminal states are supported.
- Converged non-DSTE-terminal CR3BP and two-body rendezvous examples were run.
- DSTE versus ASSET trajectory, state, control, and animated comparisons were generated.
- Solver convergence is reported separately from terminal residual.

Remaining:

- Full mission event/vehicle constraint coverage.
- Formal trade-space studies.
- Native seeds for each dynamical model.
- Fuel-optimal continuation.

### Months 10-12: Documentation and Mission Examples

Completed or advanced:

- Direct optimization examples are available for CR3BP and two-body models.
- The investigation paper documents architecture, equations, results, failures,
  and limitations.
- The Beamer presentation provides a concise technical briefing.

Remaining:

- A validated Earth-to-LLO mission case.
- A validated low-energy or ballistic lunar transfer case using the final
  mission constraint set.

## Key Performance Parameters

### Import/Export Steps

The current path is:

```text
DSTE or native seed -> mission JSON -> ASSET solve -> CSV/plots/DSTE export
```

The CLI consolidates the handoff and visualization operations, moving toward
the SOW target of one analysis step. A formal measured step count should be
recorded in a TIM demonstration rather than inferred from file count.

### Development Time

The mission adapter and reusable plotting/export commands reduce repeated
manual setup. A normalized before/after timing study has not yet been
performed, so the 50% target and 70% goal remain measurement items.

## TRL Relevance

The work advances the software toward the SOW TRL 4-to-6 objective by
demonstrating:

- an end-to-end data path;
- repeatable mission configuration;
- integration against the documented ASSET API;
- automated tests and convergence reporting;
- visual and machine-readable outputs; and
- successful nontrivial optimization examples.

TRL 6 evidence still requires representative mission validation, formal
requirements traceability, repeatable performance measurements, and a
representative operational environment.
