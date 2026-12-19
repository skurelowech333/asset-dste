"""ASSET model factories used by the generic mission adapter."""

from __future__ import annotations

import math


def build_powered_two_body(ast, mu_si, lstar_m):
    """Build a nondimensional two-body model with three acceleration controls."""
    oc = ast.OptimalControl
    vf = ast.VectorFunctions

    class PoweredTwoBody(oc.ODEBase):
        def __init__(self):
            xu = oc.ODEArguments(6, 3)
            x, y, z, vx, vy, vz = xu.XVec().tolist()
            ux, uy, uz = xu.UVec().tolist()
            radius = vf.stack(x, y, z).norm()
            r3 = radius * radius * radius
            ax = -x / r3 + ux
            ay = -y / r3 + uy
            az = -z / r3 + uz
            super().__init__(vf.stack(vx, vy, vz, ax, ay, az), 6, 3)

    return PoweredTwoBody(), math.sqrt(lstar_m ** 3 / mu_si)


def model_time_scale(model, metadata):
    """Return SI length and time scales for supported mission model types."""
    if model["type"] == "earth_moon_cr3bp":
        gm1 = float(metadata["GM1"].split()[0]) * 1.0e9
        gm2 = float(metadata["GM2"].split()[0]) * 1.0e9
        lstar = float(metadata["lstar"].split()[0]) * 1.0e3
        return lstar, math.sqrt(lstar ** 3 / (gm1 + gm2))
    options = model.get("options", {})
    lstar = float(options["lstar_km"]) * 1.0e3
    mu = float(options["mu_km3_s2"]) * 1.0e9
    return lstar, math.sqrt(lstar ** 3 / mu)
