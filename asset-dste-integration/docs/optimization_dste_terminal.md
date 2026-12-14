# DSTE-Terminal Transcription

Purpose: verify DSTE parsing, endpoint constraints, units, and ASSET
transcription. This case is expected to remain close to the DSTE seed.

```powershell
python .\dste_asset_cli.py refine `
  .\examples/dste_lunar_transfer.dste.txt `
  --mission .\examples\mission_cr3bp_continuation.yaml `
  --output .\runs\dste_terminal\solution.csv
```

![Trajectory](../plots_dste_terminal/trajectory_comparison.png)

![States](../plots_dste_terminal/state_comparison.png)

## Background and Input Data

This is the baseline DSTE-to-ASSET handoff. The input is the Earth--Moon
CR3BP integrated trajectory exported by DSTE in
`examples/dste_lunar_transfer.dste.txt`. It contains time plus six nondimensional state
components (`x,y,z,vx,vy,vz`) and DSTE metadata for `GM1`, `GM2`, `lstar`,
and the CR3BP regime. The mission target is the DSTE terminal state.

## Technical Formulation

The state and control vectors are

```text
x = [x, y, z, vx, vy, vz]
u = [ux, uy, uz]
```

The rotating-frame CR3BP equations used by the adapter have the form

```text
xdot  = vx
ydot  = vy
zdot  = vz
vxdot = 2*vy + dOmega/dx + ux
vydot = -2*vx + dOmega/dy + uy
vzdot = dOmega/dz + uz
```

The mission imposes the DSTE terminal state:

```text
x(tf) = x_DSTE(tf)
```

and minimizes the control-effort objective:

```text
J = wu * integral(||u(t)||^2 dt)
```

This explains why the optimized output should resemble the seed. The case
tests the handoff, phase construction, scaling, and transcription rather than
introducing a new terminal mission requirement.

## Technical Formulation

The state and control vectors are

```text
x = [x, y, z, vx, vy, vz]
u = [ux, uy, uz]
```

The rotating-frame CR3BP equations used by the adapter have the form

```text
xdot  = vx
ydot  = vy
zdot  = vz
vxdot = 2*vy + dOmega/dx + ux
vydot = -2*vx + dOmega/dy + uy
vzdot = dOmega/dz + uz
```

The mission imposes the DSTE terminal state:

```text
x(tf) = x_DSTE(tf)
```

and minimizes a control-effort objective:

```text
J = wu * integral(||u(t)||^2 dt)
```

This explains why the optimized output should resemble the seed. The case
tests the handoff, phase construction, scaling, and transcription rather than
introducing a new terminal mission requirement.
