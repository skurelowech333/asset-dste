# 1. Prepare the Workspace

Run commands from the repository root.

Install the environment from the repository setup file:

```powershell
python -m pip install pyyaml numpy scipy matplotlib
python -m pip install "git+https://github.com/AlabamaASRL/asset_asrl.git"
```

The same commands are recorded in the root `environment.yaml`. ASSET source
is installed as an external Python dependency; it is not bundled in this
repository.

Confirm the tool is available:

```powershell
python .\dste_asset_cli.py --help
python .\tools\run_mission.py --help
```

Place the DSTE integrated trajectory in the repository root, for example:

```text
examples/dste_lunar_transfer.dste.txt
```

The current DSTE reader expects metadata for:

```text
GM1
GM2
lstar
regime=P2;TYPE=CR3BP
```

Each trajectory row must contain:

```text
t x y z vx vy vz
```

For native CSV/JSON missions, DSTE is optional. The seed must instead provide
the canonical seven-column state history.
