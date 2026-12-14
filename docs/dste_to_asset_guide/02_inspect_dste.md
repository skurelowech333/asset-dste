# 2. Create and Validate the Mission

Inspection is native to mission generation and the dry-run step. Users do
not need a separate inspection command for the normal workflow.

Generate a starter mission directly from the DSTE output:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml
```

This command reads and validates the DSTE metadata and trajectory while
creating the initial mission definition. The output extension controls the
format: `.json` writes JSON and `.yaml` or `.yml` writes human-readable YAML.

The generator stores the resolved DSTE path in `seed.path`. Move
`mission_from_dste.yaml` without moving or copying the DSTE export and the
mission can break, so inspect the generated path before sharing the mission.

If a sidecar matching the seed stem is discovered, the solve uses its observed
trajectory envelope and tolerances. Discovery order and filenames are
documented in [DSTE export requirements](../DSTE_EXPORT_REQUIREMENTS.md).

At present, DSTE does not produce that sidecar natively. This project includes
a custom `tools/DsteMetadataExtractor.java` parser that creates the bridge file:

```powershell
javac .\tools\DsteMetadataExtractor.java
java -cp .\tools DsteMetadataExtractor `
  .\examples/dste_lunar_transfer.dste.txt `
  ".\2026 DSTE Download\dste\missionplans\patchpointsconfigfile.json" `
  .\dste_metadata.json
```

The resulting `dste_metadata.json` is project-generated metadata derived from
the DSTE trajectory and configuration file. It is not a native DSTE export.

For standalone diagnostics, the inspection command remains available:

```powershell
python .\dste_asset_cli.py inspect .\examples/dste_lunar_transfer.dste.txt
```

For standalone use, a canonical CSV copy can also be exported:

```powershell
python .\dste_asset_cli.py inspect `
  .\examples/dste_lunar_transfer.dste.txt `
  --csv .\runs\dste_seed\seed.csv
```

The inspection step checks:

- required DSTE metadata;
- seven values per row;
- finite values;
- strictly increasing time; and
- supported CR3BP regime.

At this point DSTE has supplied the seed. It has not supplied the new ASSET
mission target, objective, or path constraints.

Validate the generated YAML mission:

```powershell
python .\dste_asset_cli.py validate-mission .\mission_from_dste.yaml
```
