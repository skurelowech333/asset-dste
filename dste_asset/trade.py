"""Reusable multi-case trade-study orchestration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .asset_api import Mission


@dataclass(frozen=True)
class TradeCase:
    """One named mission configuration in a study."""

    name: str
    mission: Mission


class TradeStudy:
    """Run several Mission configurations and collect their reports."""

    def __init__(self, cases: Iterable[TradeCase]):
        self.cases = tuple(cases)
        if not self.cases:
            raise ValueError("trade study requires at least one case")

    def run(self, output_dir: str | Path) -> list[dict]:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        results = []
        for case in self.cases:
            case_dir = output_dir / case.name
            mission_path = case_dir / "mission.yaml"
            case.mission.save(mission_path)
            try:
                report = case.mission.solve(case_dir)
                result = {
                    "name": case.name,
                    "status": report.get("status"),
                    "result_classification": report.get("result_classification"),
                    "report": str(case_dir / "solution.report.json"),
                }
                result.update({
                    key: report.get(key)
                    for key in (
                        "terminal_target_residual_nd",
                        "integrated_control_m_s",
                        "max_state_delta_from_DSTE_seed_nd",
                    )
                })
            except Exception as exc:
                result = {
                    "name": case.name,
                    "status": "failed",
                    "error": str(exc),
                    "report": str(case_dir / "solution.report.json"),
                }
                report_path = case_dir / "solution.report.json"
                if report_path.is_file():
                    report = json.loads(report_path.read_text(encoding="utf-8"))
                    result.update({
                        key: report.get(key)
                        for key in (
                            "status",
                            "result_classification",
                            "solver_converged",
                            "terminal_target_residual_nd",
                            "integrated_control_m_s",
                            "max_state_delta_from_DSTE_seed_nd",
                        )
                    })
            results.append(result)
        (output_dir / "trade_summary.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8"
        )
        return results


__all__ = ["TradeCase", "TradeStudy"]
