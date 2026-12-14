# Architecture: DSTE to ASSET Handoff

```mermaid
flowchart LR
    A[DSTE integrated trajectory<br/>.dste.txt] --> B[dste_asset_cli.py<br/>validate + seed]
    B --> C[ASSET CR3BP phase<br/>LGL3 mesh]
    C --> D[ASSET optimizer]
    D --> E[ASSET CSV + report]
    E --> F[export-dste]
    F --> G[DSTE viewer<br/>state history]
```

## Data flow

1. DSTE exports its native integrated-trajectory text file. The bridge validates
   the seven-column state history, metadata, and strictly increasing
   nondimensional time.
2. `refine` maps each DSTE row to ASSET's `[state, time]` phase seed and
   remeshes it onto the requested LGL3 mesh. With a target, it appends three
   acceleration controls, applies bounds, and minimizes squared control effort.
3. ASSET writes a CSV containing the optimized state history (and controls for a
   powered solve) plus a JSON report with residuals and seed deviation.
4. `export-dste` writes the state history back to DSTE format. Controls are
   retained in a companion CSV because DSTE's integrated-trajectory format has
   no control columns.

The bridge is intentionally file-based so it works with the closed-source DSTE
desktop application and can also be called from Java with `ProcessBuilder`.
The ASSET runtime is an external dependency; ASSET source is not bundled in
this end-user bridge repository.

## Modular solver architecture

## Current architecture

```mermaid
flowchart TB
    User[User or automation] --> API[Mission API]
    User --> CLI[CLI commands]
    API --> Solver[MissionSolver]
    CLI --> Solver

    Solver --> Config[Mission configuration and validation]
    Config --> Registry[Model adapter registry]
    Registry --> CR3BP[CR3BP adapter]
    Registry --> TwoBody[Two-body adapter]
    Registry --> EPPR[EPPR adapter]
    Registry --> NBody[N-body adapter]

    Solver --> Seed[Seed input and frame preparation]
    Seed --> AdapterODE[Adapter ODE construction]
    AdapterODE --> ASSET[ASSET OptimalControl]
    Solver --> Continuation[ContinuationEngine]
    Continuation --> AdapterODE
    Continuation --> Stage[Stage solution handoff and retry policy]

    ASSET --> Solution[Solution trajectory]
    Solution --> Metrics[Analysis metrics]
    Solution --> Artifacts[ArtifactStore]
    Metrics --> Report[Solution report]
    Artifacts --> Report
    Report --> Manifest[Provenance manifest]
    Manifest --> Outputs[CSV, JSON, plots, exports]
```

### Responsibility boundaries

| Component | Responsibility |
|---|---|
| `MissionSolver` | Public library orchestration |
| CLI | Argument parsing and command dispatch |
| `mission_config.py` | Mission schema validation |
| `model_adapters.py` | Model capabilities, frames, scaling, targets, and ODE construction |
| `continuation_engine.py` | Stage ordering, solution handoff, and retry policy |
| ASSET | Transcription, automatic differentiation, and nonlinear optimization |
| `analysis/metrics.py` | Model-independent trajectory metrics |
| `artifact_store.py` | Standard output paths |
| `provenance.py` | Reproducibility and input/output hashes |

The continuation engine must remain independent of ASSET and model-specific
force logic. Model differences belong in adapters; output and analysis belong
in the artifact and analysis layers.

The mission layer is being split into explicit components:

- `model_adapters.py` contains the model registry and model capability
  validation for CR3BP, two-body, EPPR, and N-body models.
- `continuation_engine.py` owns continuation schedules, solution handoff,
  stage acceptance, persistence callbacks, and failure policies.
- ASSET-specific model builders remain outside the continuation engine.
- The Python API and CLI use the same mission runner and registry.
- `provenance.py` writes a reproducibility manifest for every solve.

To add a model, register its required options and capabilities, add its ASSET
builder, then add adapter contract tests and a mission smoke test. Do not add
model-specific force logic to the generic continuation engine.

## Run manifests

Every solve writes `run.manifest.json` beside the solution report. It records
the resolved mission, seed hash, SPICE kernel hashes, runtime versions, git
revision when available, solver report, and generated artifacts.
