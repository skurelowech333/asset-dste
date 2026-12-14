# Ephemeris-Force Continuation

## Purpose

Use a converged low-fidelity DSTE/ASSET solution as the initial guess for an
EPPR or N-body ASSET model without switching on every perturbation at once.
The proposed mechanism is a dynamics homotopy, also called force-model
continuation or perturbation continuation.

For a continuation parameter `alpha`, the intended sequence is:

```text
alpha = 0.0  ->  0.1  ->  0.2  ->  0.4  ->  0.6  ->  0.8  ->  1.0
```

At each stage, the previous converged ASSET trajectory becomes the next
stage's initial guess:

```python
solution = solve_cr3bp(dste_seed)

for alpha in (0.1, 0.2, 0.4, 0.6, 0.8, 1.0):
    model = build_ephemeris_model(perturbation_scale=alpha)
    solution = solve(model, initial_guess=solution)
```

The scale must apply only to the added non-ideal forces. The central
two-body/CR3BP dynamics, state and time scaling, endpoint constraints, and
mission constraints should remain unchanged unless the mission explicitly
requests otherwise.

## ASSET model boundary

The installed ASSET AstroModels package already exposes `EPPR` and `NBody`
model families and frame objects. The integration layer should add a small
model-builder boundary around those classes:

```python
def build_dynamics(model_config, perturbation_scale):
    if model_config["type"] == "cr3bp":
        return build_cr3bp(model_config)
    if model_config["type"] == "eppr":
        return build_eppr(
            model_config,
            perturbation_scale=perturbation_scale,
        )
    if model_config["type"] == "nbody":
        return build_nbody(
            model_config,
            perturbation_scale=perturbation_scale,
        )
    raise ValueError("unsupported dynamics model")
```

The current bridge does not yet implement EPPR or N-body model construction.
In particular, an EPPR/N-body case requires an epoch, ephemeris source,
SPICE frame, central and alternate bodies, physical parameters, and a
conversion from the DSTE rotating-frame seed into the ephemeris model's
frame. Those inputs must be explicit before a higher-fidelity solve is
attempted.

The ASSET force model should expose the perturbing acceleration separately,
or accept a scale factor at the model level. Scaling a complete EPPR right
hand side would incorrectly scale the central dynamics and the frame terms.
For example, the desired conceptual form is:

```python
acceleration = base_acceleration + (
    perturbation_scale * perturbing_acceleration
)
```

This should be implemented in the ASSET-side model adapter rather than by
post-processing the DSTE trajectory.

## Proposed mission configuration

Once the EPPR/N-body adapter exists, the mission schema can express the
continuation schedule without changing solver code:

```yaml
continuation:
  dynamics:
    parameter: perturbation_scale
    values: [0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
    on_failure: stop
```

For robust studies, a failed stage can be retried by inserting midpoint
continuation values:

```yaml
continuation:
  dynamics:
    parameter: perturbation_scale
    values: [0.0, 0.2, 0.5, 1.0]
    on_failure: retry_with_smaller_step
    min_step: 0.01
    max_retries: 8
```

When a stage at `alpha` fails, the engine retries at the midpoint between
`alpha` and the last successful value. The successful midpoint becomes the
initial guess for the original failed target. `min_step` prevents endless
refinement and `max_retries` bounds the work. The other policies are `stop`
and `raise`.

Each stage should write its own solution and report, including:

- perturbation scale;
- model and ephemeris configuration;
- convergence flag;
- terminal residual;
- objective value;
- maximum control;
- maximum deviation from the prior stage; and
- maximum deviation from the original DSTE seed.

## Acceptance test

The first useful demonstration should be a DSTE CR3BP trajectory that is
converted into a matching EPPR case. The test is successful when:

1. the `alpha=0` case reproduces the low-fidelity reference model;
2. every continuation stage uses the preceding solution as its initial
   guess;
3. the full `alpha=1` case converges without manually re-seeding;
4. terminal constraints remain satisfied at every stage; and
5. the stage reports make the force-model transition reproducible.

The same continuation runner can then be reused for N-body models and
additional perturbation sets.
