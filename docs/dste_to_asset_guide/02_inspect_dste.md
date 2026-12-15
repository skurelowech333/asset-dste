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

The powered solver derives its position bound from the seed trajectory
samples. See [DSTE export requirements](../DSTE_EXPORT_REQUIREMENTS.md) for
the input requirements and bound behavior.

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

This step validates the DSTE export only. The mission target, objective, and
path constraints are defined separately in the mission file. See
[DSTE export requirements](../DSTE_EXPORT_REQUIREMENTS.md) for the handoff
contract.

Validate the generated YAML mission:

```powershell
python .\dste_asset_cli.py validate-mission .\mission_from_dste.yaml
```
