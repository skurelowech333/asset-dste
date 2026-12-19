# 6. Interpret and Troubleshoot

[Documentation index](../README.md) · [Previous: Read the outputs](05_outputs.md)

Always check solver status and residual together:

```json
{
  "solver_converged": true,
  "solver_flags": ["ConvergenceFlags.CONVERGED"],
  "result_classification": "CONVERGED_VALID",
  "terminal_target_residual_nd": 4.4e-25
}
```

A small terminal residual alone does not prove convergence.

The result classification is intended to make automated pipelines safer:

```text
CONVERGED_VALID
CONVERGED_FEASIBILITY
TARGET_REACHED_BUT_SOLVER_FAILED
DIVERGED
```

## Expected DSTE-terminal result

If the target is `dste-terminal`, the ASSET result should remain close to the
DSTE seed. This is a handoff and transcription test.

## Expected user-defined result

If the target is `user-state`, the ASSET result may depart from DSTE. The
departure is meaningful when the solver converges and the target, controls,
and constraints are physically consistent.

## Common problems

**Missing seed**

Check that `seed.path` is relative to the mission file, not the current
terminal directory.

**Wrong model**

Do not use a CR3BP DSTE seed as evidence for a physically comparable two-body
mission. Use a native two-body seed for that purpose.

**Diverged fuel case**

The current fuel term is a smoothed control-norm proxy, not mass-depletion
fuel optimization. Use continuation and a model-consistent seed.

**Unexpectedly identical result**

Check whether the mission target is `dste-terminal` and whether seed tracking
dominates the objective.

**Path or control violation**

Review `solution.report.json`, the active bounds, phase definitions, and
control units before changing solver settings.

## Interpretation checklist

1. Confirm the solver converged.
2. Confirm the classification is `CONVERGED_VALID`.
3. Confirm the terminal residual is within the mission tolerance.
4. Confirm state and control units match the model.
5. Check position and control bounds.
6. Compare the seed and solution plots.
7. Review continuation-stage deviation.
8. Treat fuel, collision, and vehicle constraints as unverified unless
   explicitly modeled and checked.

**Next for more detail:** [Current mission schema](../CURRENT_SCHEMA_REQUIREMENTS.md),
[Python API](../PYTHON_API.md), or [Usage examples](../USAGE_EXAMPLES.md).
