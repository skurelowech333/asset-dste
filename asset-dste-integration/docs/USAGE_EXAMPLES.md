# Usage Documentation

The documentation is organized by user task rather than repeating commands
in multiple files.

## Start Here

Follow the end-to-end guide:

[`dste_to_asset_guide/README.md`](dste_to_asset_guide/README.md)

It covers workspace preparation, DSTE inspection, mission definition, the
automatic pipeline, outputs, convergence, and troubleshooting.

## Reference Documents

- [`CURRENT_SCHEMA_REQUIREMENTS.md`](CURRENT_SCHEMA_REQUIREMENTS.md) -
  implemented mission, seed, and YAML/JSON requirements
- [`OPTIMIZATION_EXAMPLES.md`](OPTIMIZATION_EXAMPLES.md) -
  representative optimization cases
- [`DSTE_ASSET_HANDOFF_SCHEMA.md`](DSTE_ASSET_HANDOFF_SCHEMA.md) -
  proposed future handoff contract

## Quick Start

```powershell
python .\tools\run_mission.py --mission .\mission_from_dste.yaml
```

Create a starter mission directly from DSTE:

```powershell
python .\dste_asset_cli.py init-from-dste `
  .\examples/dste_lunar_transfer.dste.txt `
  --output .\mission_from_dste.yaml
```

The command automatically inspects the DSTE output and creates a
human-readable YAML mission. Edit the generated target and objective before
running the mission.

## Documentation Policy

The end-to-end guide is the source for workflow commands. The schema document
is the source for supported fields. Optimization documents are evidence
records for specific mission cases.
