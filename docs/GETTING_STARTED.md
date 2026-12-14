# Getting Started

This guide takes you from a fresh checkout to a first mission run.

## 1. Install

```bash
python -m pip install pyyaml numpy scipy matplotlib
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

Alternatively, create the environment from `environment.yaml`
(`conda env create -f environment.yaml`). ASSET is an external dependency and
is not bundled with this repository.

## 2. Verify

```bash
python -m unittest discover -s tests -q
python run_mission.py --dry-run
```

The dry run validates the example mission without invoking ASSET.

## 3. Run a mission

`run_mission.py` is the single entry point for both the command line and Spyder.

### Command line

```bash
python run_mission.py
python run_mission.py --mission examples/mission_cr3bp_continuation.yaml --output runs/cr3bp
python run_mission.py --dry-run
```

| Option      | Default                                        | Purpose                          |
|-------------|------------------------------------------------|----------------------------------|
| `--mission` | `examples/mission_cr3bp_continuation.yaml`     | Mission file (JSON, YAML, YML)   |
| `--output`  | `runs/latest`                                  | Run output directory             |
| `--dry-run` | off                                            | Validate only, do not call ASSET |

### Spyder

1. Open `run_mission.py`.
2. Edit `MISSION_FILE`, `OUTPUT_DIRECTORY`, and `DRY_RUN` in the settings block near the top.
3. Press Run (F5). The result is stored in the `report` variable in the Variable Explorer.

## 4. Start from your own DSTE export

```bash
python dste_asset_cli.py init-from-dste path/to/trajectory.dste.txt --output mission_from_dste.yaml
# edit mission_from_dste.yaml (target, objective), then:
python run_mission.py --mission mission_from_dste.yaml --output runs/mission_001
```

## Next steps

- [`dste_to_asset_guide/README.md`](dste_to_asset_guide/README.md) - step-by-step workflow
- [`USAGE_EXAMPLES.md`](USAGE_EXAMPLES.md) - documentation map
- [`CURRENT_SCHEMA_REQUIREMENTS.md`](CURRENT_SCHEMA_REQUIREMENTS.md) - mission file fields
