# 1. Prepare the Workspace

[Documentation index](../README.md) · [Guide overview](README.md)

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
python .\run_mission.py --help
```

Place the DSTE integrated trajectory somewhere stable, for example:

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

For CSV missions, the seed must provide canonical columns:

```text
t_nd,x_nd,y_nd,z_nd,vx_nd,vy_nd,vz_nd
```

JSON seeds are supported by the mission reader. See
[Current schema requirements](../CURRENT_SCHEMA_REQUIREMENTS.md).

**End of step 1:** `dste_asset_cli.py --help` and `run_mission.py --help`
should work, and the DSTE seed should be readable.

**Next:** [Inspect DSTE and create a mission](02_inspect_dste.md)
