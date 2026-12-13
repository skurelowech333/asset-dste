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
