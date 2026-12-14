# ASSET-DSTE Examples

All examples use the canonical DSTE lunar transfer seed:

```text
examples/dste_lunar_transfer.dste.txt
```

The seed is the original lunar DSTE trajectory used by the CR3BP, EPPR, and
trade-study demonstrations.

## Run from the repository root

CR3BP:

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml \
  --output runs/cr3bp_example
```

EPPR:

```bash
python run_mission.py \
  --mission examples/mission_eppr_dste_continuation.yaml \
  --output runs/eppr_example
```

The EPPR example requires `de440s.bsp`, `spiceypy`, and ASSET Astro support.

## CR3BP continuation

```bash
python run_mission.py \
  --mission examples/mission_cr3bp_continuation.yaml
```

## Native EPPR continuation

```bash
python run_mission.py \
  --mission examples/mission_eppr_dste_continuation.yaml
```

The EPPR example converts the seed once into the configured model frame and
continues the perturbation scale from zero to one.

## Adaptive continuation

Adaptive retries can be enabled directly in a mission file:

```yaml
continuation:
  dynamics:
    parameter: perturbation_scale
    values: [0.0, 0.2, 0.5, 1.0]
    on_failure: retry_with_smaller_step
    min_step: 0.01
    max_retries: 8
```

Each run writes a solution report and `run.manifest.json` beside its outputs.
