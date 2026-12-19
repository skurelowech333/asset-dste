"""Model-adapter registry for the ASSET/DSTE mission layer.

Adapters intentionally contain model metadata only at this stage. The solver
and model-specific builders can be moved behind this contract incrementally
without changing mission files or the public Python API.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Protocol


class ModelAdapter(Protocol):
    name: str
    is_ephemeris: bool
    supports_dynamics_continuation: bool

    def validate_options(self, options: Mapping[str, Any]) -> None:
        """Validate model-specific options."""


@dataclass(frozen=True)
class RegisteredModel:
    name: str
    is_ephemeris: bool
    supports_dynamics_continuation: bool
    required_options: tuple[str, ...] = ()

    def validate_options(self, options: Mapping[str, Any]) -> None:
        missing = [key for key in self.required_options if key not in options]
        if missing:
            raise ValueError(
                f"{self.name} model requires options: {', '.join(missing)}"
            )

    @property
    def native_frame(self) -> str:
        return {
            "earth_moon_cr3bp": "cr3bp_rotating",
            "two_body": "inertial",
            "eppr": "eppr",
            "nbody": "nbody",
        }[self.name]

    def prepare_seed(self, rows, model, frame, ephemeris_frame=None):
        """Return seed rows in this adapter's native frame."""
        if not self.is_ephemeris or model.get("optimization_frame") == "cr3bp":
            return rows
        if model.get("seed_frame", "cr3bp") == "model":
            return rows
        if model.get("seed_frame", "cr3bp") != "cr3bp":
            raise ValueError("seed_frame must be 'cr3bp' or 'model'")
        from ephemeris_models import (
            convert_cr3bp_seed_to_eppr,
            convert_cr3bp_seed_to_nbody,
        )
        converter = (
            convert_cr3bp_seed_to_eppr
            if self.name == "eppr" else convert_cr3bp_seed_to_nbody
        )
        return [[point[6], *point[:6]] for point in converter(ephemeris_frame, rows)]

    def build_ode(
        self, ast, model, *, metadata=None, trajectory_context=None,
        perturbation_scale=1.0,
    ):
        """Build the ASSET ODE and return (ode, lstar, tstar, frame)."""
        if self.name == "two_body":
            from mission_models import build_powered_two_body
            options = model.get("options", {})
            lstar = float(options["lstar_km"]) * 1.0e3
            ode, tstar = build_powered_two_body(
                ast, float(options["mu_km3_s2"]) * 1.0e9, lstar
            )
            return ode, lstar, tstar, None
        if self.is_ephemeris:
            from ephemeris_models import (
                build_ephemeris_ode,
                make_cr3bp_frame_scaled_ode,
            )
            ode, lstar, tstar, frame = build_ephemeris_ode(
                ast, model, perturbation_scale
            )
            if model.get("optimization_frame") == "cr3bp":
                options = model["options"]
                ode = make_cr3bp_frame_scaled_ode(
                    ast,
                    frame,
                    options["P2_mu_km3_s2"],
                    options["P1_mu_km3_s2"],
                    lambda r, v, t: frame.CR3BPEOMs(
                        r, v, otherAccs=[], otherEOMs=[]
                    ),
                    lambda r, v, t: frame.EPPREOMs(
                        r, v, t,
                        ActiveAltBodies=options.get("active_alt_bodies", "All"),
                        Enable_J2=bool(options.get("enable_j2", False)),
                    ),
                    perturbation_scale,
                )
            return ode, lstar, tstar, frame
        if self.name == "earth_moon_cr3bp":
            if metadata is None:
                raise ValueError("CR3BP ODE construction requires seed metadata")
            normalization = self.normalization(
                metadata, model, trajectory_context=trajectory_context
            )
            gm1 = normalization["gm1"]
            gm2 = normalization["gm2"]
            lstar = normalization["lstar"]
            return _build_cr3bp_ode(ast, gm1, gm2, lstar), lstar, math.sqrt(
                lstar ** 3 / (gm1 + gm2)
            ), None
        raise ValueError(f"no ODE builder registered for {self.name}")

    def normalization(self, metadata, model, *, trajectory_context=None):
        """Return SI normalization values needed by generic phase setup."""
        trajectory = (trajectory_context or {}).get("trajectory", {})
        context_norm = trajectory.get("normalization") or {}
        context_bodies = trajectory.get("bodies") or {}
        if self.name == "earth_moon_cr3bp":
            primary = context_bodies.get("primary", {})
            secondary = context_bodies.get("secondary", {})
            gm1_raw = primary.get("mu_km3_s2") or metadata.get("GM1")
            gm2_raw = secondary.get("mu_km3_s2") or metadata.get("GM2")
            lstar_raw = context_norm.get("lstar") or metadata.get("lstar")
            if gm1_raw is None or gm2_raw is None or lstar_raw is None:
                raise ValueError(
                    "CR3BP normalization requires primary/secondary mu and lstar"
                )
            gm1 = float(str(gm1_raw).split()[0]) * 1.0e9
            gm2 = float(str(gm2_raw).split()[0]) * 1.0e9
            lstar = float(str(lstar_raw).split()[0]) * 1.0e3
            return {
                "gm1": gm1,
                "gm2": gm2,
                "lstar": lstar,
                "mu": gm2 / (gm1 + gm2),
                "tstar": math.sqrt(lstar ** 3 / (gm1 + gm2)),
            }
        if self.name == "two_body":
            options = model["options"]
            lstar = float(options["lstar_km"]) * 1.0e3
            mu = float(options["mu_km3_s2"]) * 1.0e9
            return {"gm1": mu, "gm2": 0.0, "lstar": lstar,
                    "mu": 0.0, "tstar": math.sqrt(lstar ** 3 / mu)}
        options = model["options"]
        lstar = float(options["lstar_km"]) * 1.0e3
        gm1 = float(options["P1_mu_km3_s2"]) * 1.0e9
        gm2 = float(options.get("P2_mu_km3_s2", 0.0)) * 1.0e9
        return {"gm1": gm1, "gm2": gm2, "lstar": lstar,
                "mu": gm2 / (gm1 + gm2) if gm2 else 0.0,
                "tstar": math.sqrt(lstar ** 3 / (gm1 + gm2))}

    def build_controlled_ode(
        self, ast, model, *, metadata=None, trajectory_context=None
    ):
        if self.name != "earth_moon_cr3bp":
            raise ValueError(
                f"controlled CR3BP ODE is not available for {self.name}"
            )
        return self.build_ode(
            ast, model, metadata=metadata, trajectory_context=trajectory_context
        )[0]

    def resolve_target_state(
        self,
        target_type,
        rows,
        metadata,
        *,
        radius_nd=None,
        angle_rad=0.0,
        orbit_altitude_km=None,
    ):
        """Resolve model-native target states without CLI model branches."""
        if target_type == "dste-terminal":
            return rows[-1][1:]
        if target_type == "circular-orbit":
            radius = float(radius_nd)
            center_x = 1.0 - self._mass_ratio(metadata) if self.name == "earth_moon_cr3bp" else 0.0
            rx, ry = radius * math.cos(angle_rad), radius * math.sin(angle_rad)
            vc = 1.0 / math.sqrt(radius)
            return [
                center_x + rx, ry, 0.0,
                -vc * math.sin(angle_rad) + ry,
                vc * math.cos(angle_rad) - rx, 0.0,
            ]
        if target_type == "lunar-circular-orbit":
            if self.name != "earth_moon_cr3bp":
                raise ValueError(
                    "lunar-circular-orbit requires earth_moon_cr3bp"
                )
            mu = self._mass_ratio(metadata)
            moon_x = 1.0 - mu
            moon_radius_nd = float(metadata["rP2"].split()[0])
            target_radius = moon_radius_nd + float(orbit_altitude_km) / (
                float(metadata["lstar"].split()[0])
            )
            dx, dy = rows[-1][1] - moon_x, rows[-1][2]
            angle = math.atan2(dy, dx)
            rx, ry = target_radius * math.cos(angle), target_radius * math.sin(angle)
            vc = math.sqrt(mu / target_radius)
            return [
                moon_x + rx, ry, 0.0,
                -vc * math.sin(angle) + ry,
                vc * math.cos(angle) - rx, 0.0,
            ]
        return None

    def diagnostics(self, model):
        return {
            "adapter": self.name,
            "native_frame": self.native_frame,
            "is_ephemeris": self.is_ephemeris,
            "supports_dynamics_continuation": self.supports_dynamics_continuation,
            "options": dict(model.get("options", {})),
        }

    @staticmethod
    def _mass_ratio(metadata):
        gm1 = float(metadata["GM1"].split()[0])
        gm2 = float(metadata["GM2"].split()[0])
        return gm2 / (gm1 + gm2)


def _build_cr3bp_ode(ast, gm1, gm2, lstar):
    vf = ast.VectorFunctions
    oc = ast.OptimalControl
    mu = gm2 / (gm1 + gm2)

    class PoweredCR3BP(oc.ODEBase):
        def __init__(self):
            xu = oc.ODEArguments(6, 3)
            x, y, z, vx, vy, vz = xu.XVec().tolist()
            ux, uy, uz = xu.UVec().tolist()
            r1 = vf.stack(x + mu, y, z).norm()
            r2 = vf.stack(x - 1.0 + mu, y, z).norm()
            ax = 2 * vy + x - (1 - mu) * (x + mu) / r1**3 - mu * (x - 1 + mu) / r2**3 + ux
            ay = -2 * vx + y - (1 - mu) * y / r1**3 - mu * y / r2**3 + uy
            az = -(1 - mu) * z / r1**3 - mu * z / r2**3 + uz
            super().__init__(vf.stack(vx, vy, vz, ax, ay, az), 6, 3)

    return PoweredCR3BP()


MODEL_ADAPTERS = {
    "earth_moon_cr3bp": RegisteredModel(
        "earth_moon_cr3bp", False, True
    ),
    "two_body": RegisteredModel("two_body", False, False),
    "eppr": RegisteredModel(
        "eppr",
        True,
        True,
        (
            "P1_name", "P2_name", "P1_mu_km3_s2", "P2_mu_km3_s2",
            "lstar_km", "epoch_jd0", "epoch_jdf",
        ),
    ),
    "nbody": RegisteredModel(
        "nbody",
        True,
        True,
        ("P1_name", "P1_mu_km3_s2", "lstar_km", "epoch_jd0", "epoch_jdf"),
    ),
}


def get_model_adapter(model_type: str) -> RegisteredModel:
    try:
        return MODEL_ADAPTERS[model_type]
    except KeyError as exc:
        supported = ", ".join(sorted(MODEL_ADAPTERS))
        raise ValueError(
            f"Unsupported model {model_type!r}; supported models: {supported}"
        ) from exc
