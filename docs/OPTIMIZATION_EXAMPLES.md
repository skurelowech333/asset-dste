# Optimization Examples

These examples show the intended problem setup, not proof that a solution is
flight-ready.

## 1. DSTE terminal-state handoff

```yaml
seed:
  path: dste_lunar_transfer.dste.txt
  format: dste
target:
  type: dste-terminal
constraints:
  position_bound_nd: 2.0
objective:
  terms:
    - type: control_effort
      weight: 1.0
```

Use this to test whether ASSET can reproduce or minimally modify the DSTE
terminal state.

## 2. Seed-tracking transfer

```yaml
target:
  type: dste-terminal
constraints:
  position_bound_nd: 2.0
objective:
  terms:
    - type: control_effort
      weight: 1.0
    - type: seed_deviation
      weight: 0.02
```

Increase the seed-deviation weight to hold the solution closer to DSTE.
Decrease it when the target and constraints legitimately require departure.

## 3. User-state target

```yaml
target:
  type: user-state
  options:
    state: [0.875, -0.03, 0.0, -0.015, 0.035, 0.0]
constraints:
  position_bound_nd: 2.0
  control_bounds:
    component_max_m_s2: 0.01
objective:
  terms:
    - type: control_effort
      weight: 1.0
```

State units must match the selected model. Validate the target against
physical vehicle and mission requirements before solving.

## 4. Circular orbit target

```yaml
target:
  type: circular-orbit
  options:
    radius_nd: 0.04
```

The adapter's circular-orbit convention is model-dependent. Use
`lunar-circular-orbit` for the Earth-Moon CR3BP lunar-altitude target.

## 5. Dynamics continuation

```yaml
continuation:
  dynamics:
    parameter: perturbation_scale
    values: [0.0, 0.25, 0.5, 0.75, 1.0]
    on_failure: retry_with_smaller_step
    min_step: 0.01
    max_retries: 8
```

This is appropriate for supported ephemeris models. The two-body adapter
does not support the dynamics-continuation feature.

## Review every result

At minimum, verify:

- `solver_converged`;
- `result_classification`;
- terminal target residual;
- control acceleration;
- position bounds;
- continuation-stage residuals;
- units and frame assumptions; and
- any mission-specific constraints absent from the repository schema.
