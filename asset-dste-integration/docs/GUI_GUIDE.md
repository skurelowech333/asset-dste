# Graphical User Interface

For users who do not want to use the command line, double-click:

```text
tools\launch_mission_gui.bat
```

The GUI is a lightweight Tkinter front end over the same mission pipeline.
It does not create a second solver or hide the mission JSON/YAML.
It uses a clean University of Alabama-inspired crimson, black, gray, and
white color palette with a modern card layout. No institutional image assets
are required.

## Workflow

1. Select a DSTE trajectory.
2. Click **Create Mission**.
3. Edit the generated YAML if a different target or objective is needed.
4. Click **Dry Run** to inspect the formulation.
5. Click **Run Mission**.
6. Click **Open Output** to view plots, reports, and exported files.

The output folder contains the same artifacts as the command-line workflow:

```text
seed.csv
resolved_mission.json
solution.csv
solution.report.json
plots/
asset_solution.dste.txt
```

The GUI can also open an existing JSON or YAML mission directly. The
`tools/mission_gui.py` file can be run from Spyder or Python without the batch file.

For a trajectory animation that verifies identical terminal states, use the
optional tool after running a mission whose target is `dste-terminal`:

```powershell
python .\tools\make_trajectory_gif.py `
  .\path\to\trajectory.dste.txt `
  .\runs\dste_terminal\solution.csv `
  --output .\runs\dste_terminal\dste_terminal.gif `
  --require-same-terminal
```

The command fails instead of producing a misleading animation if the terminal
state difference exceeds the default `1e-8` nondimensional tolerance.
