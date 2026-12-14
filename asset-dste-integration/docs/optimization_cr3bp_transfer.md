# User-Defined CR3BP Transfer

Purpose: optimize to a mission-defined terminal state rather than the DSTE
endpoint.

```powershell
python .\dste_asset_cli.py refine `
  .\examples/dste_lunar_transfer.dste.txt `
  --mission .\examples\mission_cr3bp_transfer_optimization.json `
  --output .\runs\cr3bp_transfer\solution.csv
```

Expected result: converged LGL7 solve with terminal residual near
`4.4e-25 nd` and maximum seed deviation near `0.136 nd`.

![Trajectory](../plots_cr3bp_optimized_final/trajectory_comparison.png)

![Controls](../plots_cr3bp_optimized_final/asset_controls.png)

## Background and Input Data

The input seed is the DSTE Earth--Moon CR3BP trajectory
`examples/dste_lunar_transfer.dste.txt`, including its time history, six-state history,
and gravitational scaling metadata. The mission file replaces the DSTE
terminal condition with a user-defined six-state target. The optimizer
therefore uses DSTE geometry only as an initial guess and reference, not as
the mission definition.

## Technical Formulation

The powered CR3BP phase uses

```text
x = [x, y, z, vx, vy, vz]
u = [ux, uy, uz]
```

with rotating-frame dynamics

```text
xdot  = vx
ydot  = vy
zdot  = vz
vxdot = 2*vy + dOmega/dx + ux
vydot = -2*vx + dOmega/dy + uy
vzdot = dOmega/dz + uz
```

Unlike the DSTE-terminal case, the terminal condition is mission-defined:

```text
x(tf) = x_target
```

The objective combines control effort and optional seed tracking:

```text
J = wu * integral(||u(t)||^2 dt)
  + ws * integral(||x(t) - x_seed(t)||^2 dt)
```

The seed-tracking term is a continuation aid; it does not define the mission
target. LGL7 represents the state and control histories at
Legendre--Gauss--Lobatto nodes while the phase builder enforces the dynamics,
boundary conditions, terminal target, and configured state/control bounds.

## Interpretation

The terminal residual measures target satisfaction, while solver convergence
is reported independently. The maximum seed deviation measures how much the
mission-defined optimization changes the DSTE geometry. Nonzero deviation
with `ConvergenceFlags.CONVERGED` is expected evidence that this is an
optimization rather than a DSTE endpoint transcription.
