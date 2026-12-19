# ASSET-DSTE Examples

All examples use the canonical DSTE lunar transfer seed:

```text
examples/dste_lunar_transfer.dste.txt
```

The seed is the original lunar DSTE trajectory used by the CR3BP, EPPR, and
trade-study demonstrations. For a full first-run workflow, see the
[Getting Started guide](../docs/GETTING_STARTED.md) and
[DSTE-to-ASSET walkthrough](../docs/DSTE_TO_ASSET.md).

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
See [EPPR and N-body continuation](../docs/ephemeris_continuation.md) for the
model and continuation details.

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
See [EPPR and N-body continuation](../docs/ephemeris_continuation.md) for
the retry behavior and continuation settings.

## Apollo 11 Horizons reference

`nasa_horizons_apollo11_1969-07-16.txt` is a public NASA/JPL Horizons
geometric vector export for the Apollo 11 S-IVB spacecraft, centered on Earth,
using DE441 and the Ecliptic of J2000 reference frame. It covers the first
roughly 31 hours after translunar injection at six-hour intervals.

The normalized comparison fixture is:

```text
examples/trajectory_apollo11_horizons_v1.yaml
```

Regenerate it with:

```powershell
python tools/convert_horizons_apollo11.py
```

The converter aligns the initial Earth-centered state with the Earth-Moon
CR3BP rotating frame and applies nominal Earth-Moon normalization. This is a
real mission reference for comparison, not a claim that Apollo 11 was flown
using CR3BP dynamics.

Run the comparison mission with:

```powershell
python run_mission.py `
  --mission examples/mission_apollo11_horizons.yaml `
  --output runs/apollo11_horizons/solve
```

The framework-level acceptance checks for this reference are:

```powershell
python -m unittest tests.test_real_world_reference -v
```

They verify the NASA source provenance, CR3BP model/frame/normalization,
monotonic normalized states, mission seed resolution, and the independent
Horizons Moon-centered closest-approach data. The checks intentionally do not
claim that the real spacecraft trajectory obeys ideal CR3BP dynamics.
See [Architecture](../docs/ARCHITECTURE.md) for the model assumptions.

## ASSET trade study

The ASSET-backed trade-study example varies the control-effort objective while
holding the Apollo terminal target and position bound fixed:

```powershell
python tools/apollo11_asset_trade_study.py
```

It writes one ASSET report per case plus a comparison plot under
`runs/apollo11_horizons/trade_study/`. The cases are deliberately retained
even when ASSET returns an `ACCEPTABLE` rather than strict `CONVERGED` status,
so model-fit and control-effort tradeoffs remain inspectable.
For the programmatic mission and trade-study API, see the
[Python API guide](../docs/PYTHON_API.md).
