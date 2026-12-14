# SPICE Kernels

The large DE440 binary kernel is intentionally not committed to the Git
repository. Download `de440s.bsp` separately and place it in this directory
before running EPPR examples. The text kernels in this directory are retained.

The two text kernels in this directory are:

- `naif0012.tls` - leap seconds
- `pck00011.tpc` - physical constants

Configure the mission `spice_kernels` paths relative to the mission file.
For example:

```yaml
model:
  type: eppr
  seed_frame: cr3bp
  options:
    P1_name: EARTH
    P2_name: MOON
    P1_mu_km3_s2: 398600.435436
    P2_mu_km3_s2: 4902.800066
    lstar_km: 384400.0
    epoch_jd0: 2451545.0
    epoch_jdf: 2451578.6
    ephemeris_samples: 400
    spice_frame: J2000
    spice_kernels:
      - ../data/spice/naif0012.tls
      - ../data/spice/pck00011.tpc
      - ../data/spice/de440s.bsp
```

`de440s.bsp` is not included. Obtain it separately only if its planetary
ephemeris is required, place it in this directory, and keep the resulting
kernel hash reproducible in run manifests.

EPPR execution additionally requires `spiceypy` and ASSET Astro support.
