"""Public DSTE-ASSET Python interface.

Imports are lazy so command-line compatibility shims can import individual
package modules without eagerly importing the ASSET-backed runner.
"""

__all__ = ["Mission", "MissionSolver", "TradeCase", "TradeStudy", "load_trajectory"]


def __getattr__(name):
    if name == "Mission":
        from .asset_api import Mission
        return Mission
    if name == "MissionSolver":
        from .mission_solver import MissionSolver
        return MissionSolver
    if name in {"TradeCase", "TradeStudy"}:
        from .trade import TradeCase, TradeStudy
        return {"TradeCase": TradeCase, "TradeStudy": TradeStudy}[name]
    if name == "load_trajectory":
        from .trajectory import load_trajectory
        return load_trajectory
    raise AttributeError(name)
