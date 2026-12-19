import json
import os
import tempfile
import unittest
from pathlib import Path

from dste_asset.dste_source import read_dste
from dste_asset.mission_config import load_mission, write_mission
from dste_asset.mission_runner import run_mission
from dste_asset.trajectory_schema import from_dste, yaml


@unittest.skipUnless(
    os.environ.get("RUN_ASSET_INTEGRATION") == "1",
    "set RUN_ASSET_INTEGRATION=1 to run ASSET integration tests",
)
class SolverEquivalenceTests(unittest.TestCase):
    def test_dste_yaml_json_solve_results_match(self):
        root = Path(__file__).parents[1]
        dste = root / "examples" / "dste_lunar_transfer.dste.txt"
        mission_template = load_mission(root / "examples" / "mission_cr3bp_yaml.yaml")
        metadata, rows = read_dste(dste)
        document = from_dste(metadata, rows)

        with tempfile.TemporaryDirectory() as directory:
            run_root = Path(directory)
            yaml_path = run_root / "seed.yaml"
            json_path = run_root / "seed.json"
            yaml_path.write_text(yaml.safe_dump(document), encoding="utf-8")
            json_path.write_text(json.dumps(document), encoding="utf-8")
            reports = []
            for name, seed, seed_format in (
                ("dste", dste, "dste"),
                ("yaml", yaml_path, "yaml"),
                ("json", json_path, "json"),
            ):
                mission = dict(mission_template)
                mission["seed"] = {"path": str(seed), "format": seed_format}
                mission_path = run_root / f"{name}.mission.yaml"
                write_mission(mission_path, mission)
                reports.append(run_mission(
                    mission_path,
                    output_dir=run_root / name,
                    auto_plot=False,
                    auto_export=False,
                ))
        self.assertEqual(
            [report["result_classification"] for report in reports],
            ["CONVERGED_VALID"] * 3,
        )
        residuals = [
            report["terminal_target_residual_nd"] for report in reports
        ]
        self.assertLess(max(residuals) - min(residuals), 1.0e-10)
