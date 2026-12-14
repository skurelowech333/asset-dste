"""ASSET EPPR/N-body model factories with force-model continuation.

The module keeps the optional ASSET/SPICE dependency lazy so the file-based
CR3BP and two-body workflows remain importable without the ASSET runtime.
"""

from __future__ import annotations

import math


SUPPORTED_EPHEMERIS_MODELS = {"eppr", "nbody"}


def make_scaled_ode(ast, ideal_eom, full_eom, perturbation_scale):
    """Build the native-frame scaled ODE used by the default adapter."""
    vf = ast.VectorFunctions
    oc = ast.OptimalControl
    scale = float(perturbation_scale)

    class ScaledEphemerisODE(oc.ODEBase):
        def __init__(self):
            xu = oc.ODEArguments(6, 3)
            r = xu.XVec().head3()
            v = xu.XVec().tail3()
            t = xu[6]
            u = xu.UVec()
            ideal = ideal_eom(r, v, t)
            full = full_eom(r, v, t)
            acceleration = [
                ideal[index + 3]
                + scale * (full[index + 3] - ideal[index + 3])
                + u[index]
                for index in range(3)
            ]
            super().__init__(vf.stack(v[0], v[1], v[2], *acceleration), 6, 3)

    return ScaledEphemerisODE()


def make_cr3bp_frame_scaled_ode(
    ast, frame, p2_mu_km3_s2, p1_mu_km3_s2, ideal_eom, full_eom,
    perturbation_scale,
):
    """Build EPPR perturbation continuation with CR3BP-frame state variables.

    The requested phase state remains the fixed Earth-Moon CR3BP rotating
    state. Only the perturbation difference is evaluated through the
    ephemeris frame and mapped back to that rotating frame.
    """
    vf = ast.VectorFunctions
    oc = ast.OptimalControl
    scale = float(perturbation_scale)
    mu = float(p2_mu_km3_s2) / (
        float(p1_mu_km3_s2) + float(p2_mu_km3_s2)
    )
    native_to_eppr = frame.NDInertial_to_Frame_Func()

    class CR3BPFrameScaledODE(oc.ODEBase):
        def __init__(self):
            xu = oc.ODEArguments(6, 3)
            x, y, z, vx, vy, vz = xu.XVec().tolist()
            t = xu[6]
            u = xu.UVec()
            r = vf.stack(x, y, z)
            v = vf.stack(vx, vy, vz)

            c, s = vf.cos(t), vf.sin(t)
            inertial_r = vf.stack(
                c * x - s * y,
                s * x + c * y,
                z,
            )
            inertial_v = vf.stack(
                c * (vx - y) - s * (vy + x),
                s * (vx - y) + c * (vy + x),
                vz,
            )
            inertial_state = vf.stack(inertial_r, inertial_v, t)
            eppr_state = native_to_eppr.eval(inertial_state)
            eppr_r = eppr_state.head3()
            eppr_v = eppr_state.segment3(3)
            ideal_eppr = ideal_eom(eppr_r, eppr_v, t)
            full_eppr = full_eom(eppr_r, eppr_v, t)
            delta_eppr = vf.stack(*[
                full_eppr[index + 3] - ideal_eppr[index + 3]
                for index in range(3)
            ])

            # The EPPR frame is a time-varying, normalized rotating frame.
            # The perturbation difference is linear under the inverse frame
            # rotation and length scale; common frame terms cancel.
            dcm = vf.ColMatrix(frame.RotFunc.eval(t), 3, 3)
            rscale = frame.RFunc.eval(t)[0]
            delta_inertial = dcm * delta_eppr * rscale
            delta_rotating = vf.stack(
                c * delta_inertial[0] + s * delta_inertial[1],
                -s * delta_inertial[0] + c * delta_inertial[1],
                delta_inertial[2],
            )

            r1 = vf.stack(x + mu, y, z)
            r2 = vf.stack(x - 1.0 + mu, y, z)
            a_ideal = vf.stack(
                x + 2.0 * vy
                - (1.0 - mu) * r1[0] / r1.norm() ** 3
                - mu * r2[0] / r2.norm() ** 3,
                y - 2.0 * vx
                - (1.0 - mu) * r1[1] / r1.norm() ** 3
                - mu * r2[1] / r2.norm() ** 3,
                -(1.0 - mu) * r1[2] / r1.norm() ** 3
                - mu * r2[2] / r2.norm() ** 3,
            )
            acceleration = [
                a_ideal[index]
                + scale * delta_rotating[index]
                + u[index]
                for index in range(3)
            ]
            super().__init__(vf.stack(v[0], v[1], v[2], *acceleration), 6, 3)

    return CR3BPFrameScaledODE()


def _options(model):
    options = model.get("options", {})
    required = ("P1_name", "P1_mu_km3_s2", "lstar_km",
                "epoch_jd0", "epoch_jdf")
    missing = [name for name in required if name not in options]
    if model["type"] == "eppr":
        required = required + ("P2_name", "P2_mu_km3_s2")
        missing = [name for name in required if name not in options]
    if missing:
        raise ValueError(
            f"{model['type']} model is missing options: {', '.join(missing)}"
        )
    if float(options["epoch_jdf"]) <= float(options["epoch_jd0"]):
        raise ValueError("epoch_jdf must be greater than epoch_jd0")
    if int(options.get("ephemeris_samples", 3000)) < 2:
        raise ValueError("ephemeris_samples must be at least 2")
    return options


def build_ephemeris_ode(ast, model, perturbation_scale=1.0):
    """Build a controlled EPPR/N-body ODE at one continuation stage.

    ``perturbation_scale=0`` retains the corresponding ideal model and
    ``perturbation_scale=1`` enables the complete configured perturbation
    model. The central ideal dynamics are never scaled.
    """
    if model.get("type") not in SUPPORTED_EPHEMERIS_MODELS:
        raise ValueError(f"unsupported ephemeris model: {model.get('type')!r}")
    if not 0.0 <= float(perturbation_scale) <= 1.0:
        raise ValueError("perturbation_scale must be between 0 and 1")

    options = _options(model)
    try:
        import spiceypy as spice
    except ImportError as exc:
        raise RuntimeError("EPPR/N-body models require spiceypy") from exc
    for kernel in options.get("spice_kernels", []):
        spice.furnsh(str(kernel))
    try:
        from asset_asrl.Astro.Extensions.EPPRFrame import EPPRFrame
        from asset_asrl.Astro.Extensions.NBodyFrame import NBodyFrame
    except ImportError as exc:
        raise RuntimeError(
            "EPPR/N-body models require ASSET Astro extensions and SPICE"
        ) from exc

    lstar = float(options["lstar_km"]) * 1.0e3
    p1_mu = float(options["P1_mu_km3_s2"]) * 1.0e9
    jd0 = float(options["epoch_jd0"])
    jdf = float(options["epoch_jdf"])
    samples = int(options.get("ephemeris_samples", 3000))
    spice_frame = options.get("spice_frame", "J2000")
    active_bodies = options.get("active_alt_bodies", "All")
    if active_bodies != "All" and not isinstance(active_bodies, list):
        raise ValueError("active_alt_bodies must be 'All' or a list")

    if model["type"] == "eppr":
        p2_mu = float(options["P2_mu_km3_s2"]) * 1.0e9
        frame = EPPRFrame(
            options["P1_name"], p1_mu,
            options["P2_name"], p2_mu,
            lstar, jd0, jdf, samples, spice_frame,
        )
        alt_bodies = active_bodies
        if alt_bodies != "All":
            frame.AddSpiceBodies(alt_bodies, N=samples)
            # EPPRFrame expects this attribute when a restricted body list is
            # passed to EPPREOMs.
            frame.ActiveAltBodies = alt_bodies
        ideal_eom = lambda r, v, t: frame.CR3BPEOMs(
            r, v, otherAccs=[], otherEOMs=[]
        )
        full_eom = lambda r, v, t: frame.EPPREOMs(
            r, v, t,
            ActiveAltBodies=active_bodies,
            Enable_J2=bool(options.get("enable_j2", False)),
        )
        model_tstar = frame.tstar
    else:
        from asset_asrl.Astro.Extensions.NBodyFrame import NBodyFrame
        frame = NBodyFrame(
            options["P1_name"], p1_mu, lstar,
            jd0, jdf, samples, spice_frame,
        )
        alt_bodies = options.get("alternate_bodies", [])
        if not isinstance(alt_bodies, list):
            raise ValueError("alternate_bodies must be a list")
        frame.AddSpiceBodies(alt_bodies, N=samples)
        ideal_eom = lambda r, v, t: frame.TwoBodyEOMs(
            r, v, otherAccs=[], otherEOMs=[]
        )
        full_eom = lambda r, v, t: frame.NBodyEOMs(
            r, v, t,
            otherAccs=[], otherEOMs=[],
            ActiveAltBodies="All",
            Enable_J2=bool(options.get("enable_j2", False)),
            Enable_P1_Acc=bool(options.get("enable_p1_acc", True)),
        )
        model_tstar = frame.tstar

    return make_scaled_ode(
        ast, ideal_eom, full_eom, perturbation_scale
    ), lstar, model_tstar, frame


def convert_cr3bp_seed_to_eppr(frame, rows):
    """Convert DSTE rotating-frame rows to the EPPR frame.

    DSTE rows are assumed to use the standard nondimensional CR3BP rotating
    frame. The conversion first restores inertial position/velocity at the
    DSTE epoch and then delegates the ephemeris-frame conversion to ASSET.
    """
    converted = []
    for row in rows:
        t, x, y, z, vx, vy, vz = row[:7]
        c, s = math.cos(t), math.sin(t)
        relative_position = [
            c * x - s * y,
            s * x + c * y,
            z,
        ]
        relative_velocity = [
            c * (vx - y) - s * (vy + x),
            s * (vx - y) + c * (vy + x),
            vz,
        ]
        # EPPRFrame expects inertial states referenced to the solar-system
        # barycenter, whereas the CR3BP seed is relative to the Earth-Moon
        # barycenter. Add the ephemeris barycenter state before conversion.
        barycenter = frame.BCTable.Interpolate(t)
        inertial_position = [
            relative_position[i] + barycenter[i] for i in range(3)
        ]
        inertial_velocity = [
            relative_velocity[i] + barycenter[i + 3] for i in range(3)
        ]
        converted.append([
            *inertial_position, *inertial_velocity, t,
        ])
    return frame.NDInertial_to_EPPR(converted)


def convert_cr3bp_seed_to_nbody(frame, rows):
    """Convert DSTE rotating-frame rows into an N-body primary-centered frame."""
    inertial = []
    for row in rows:
        t, x, y, z, vx, vy, vz = row[:7]
        c, s = math.cos(t), math.sin(t)
        inertial.append([
            c * x - s * y,
            s * x + c * y,
            z,
            c * (vx - y) - s * (vy + x),
            s * (vx - y) + c * (vy + x),
            vz,
            t,
        ])
    return frame.NDInertial_to_Frame(inertial)


def convert_eppr_trajectory_to_cr3bp(frame, rows):
    """Map EPPR-frame rows back to the original CR3BP rotating frame."""
    import numpy as np

    inertial = frame.EPPR_to_NDInertial([
        np.asarray([*row[1:7], row[0]], dtype=float) for row in rows
    ])
    converted = []
    for point in inertial:
        t = point[6]
        barycenter = frame.BCTable.Interpolate(t)
        relative_position = np.asarray(point[:3]) - np.asarray(barycenter[:3])
        relative_velocity = np.asarray(point[3:6]) - np.asarray(barycenter[3:6])
        c, s = math.cos(t), math.sin(t)
        position = [
            c * relative_position[0] + s * relative_position[1],
            -s * relative_position[0] + c * relative_position[1],
            relative_position[2],
        ]
        rotating_velocity = [
            c * relative_velocity[0] + s * relative_velocity[1] + position[1],
            -s * relative_velocity[0] + c * relative_velocity[1] - position[0],
            relative_velocity[2],
        ]
        converted.append([t, *position, *rotating_velocity])
    return converted
