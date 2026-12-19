import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

import dste_asset_cli
from dste_asset.mission_config import load_mission, validate_mission


ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "examples" / "dste_lunar_transfer.dste.txt"
MISSION = ROOT / "examples" / "mission_cr3bp_continuation.yaml"


@unittest.skipUnless(SEED.exists(), "DSTE fixture not present")
class CliWorkflowTests(unittest.TestCase):
    def test_init_from_dste_writes_yaml_template(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "mission.yaml"
            code = dste_asset_cli.main([
                "init-from-dste", str(SEED), "--output", str(output),
            ])
            mission = load_mission(output)
        self.assertEqual(code, 0)
        self.assertEqual(mission["model"]["type"], "earth_moon_cr3bp")
        self.assertEqual(mission["target"]["type"], "dste-terminal")
        self.assertEqual(mission["_seed_summary"]["samples"], 7752)

    def test_init_from_dste_writes_json_when_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "mission.json"
            dste_asset_cli.main([
                "init-from-dste", str(SEED), "--output", str(output),
            ])
            mission = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(mission["schema"], "dste-asset-mission-v1")
        self.assertEqual(mission["seed"]["format"], "dste")

    def test_dry_run_reports_seed_diagnostics_and_metadata(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = dste_asset_cli.main(["solve", str(MISSION), "--dry-run"])
        output = json.loads(stream.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(output["seed_samples"], 7752)
        self.assertGreater(output["recommended_position_bound_nd"], 1.0)
        self.assertEqual(output["position_bound_source"], "trajectory_samples")

    def test_write_csv_adds_control_columns(self):
        rows = [[0.0, 1, 2, 3, 4, 5, 6, 0.1, 0.2, 0.3]]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "solution.csv"
            dste_asset_cli.write_csv(output, rows)
            with output.open(newline="", encoding="utf-8") as stream:
                header = next(csv.reader(stream))
        self.assertEqual(header[-3:], ["ux_nd", "uy_nd", "uz_nd"])

    def test_validate_rejects_unknown_model(self):
        mission = {
            "model": {"type": "unknown"},
            "phases": [{"name": "main", "segments": 10}],
            "target": {"type": "none"},
        }
        with self.assertRaisesRegex(ValueError, "Unsupported model"):
            validate_mission(mission)

    def test_validate_rejects_unknown_target(self):
        mission = {
            "model": {"type": "earth_moon_cr3bp"},
            "phases": [{"name": "main", "segments": 10}],
            "target": {"type": "unknown"},
        }
        with self.assertRaisesRegex(ValueError, "Unsupported target"):
            validate_mission(mission)

    def test_validate_rejects_short_phase(self):
        mission = {
            "model": {"type": "earth_moon_cr3bp"},
            "phases": [{"name": "main", "segments": 1}],
            "target": {"type": "none"},
        }
        with self.assertRaisesRegex(ValueError, "at least two"):
            validate_mission(mission)


if __name__ == "__main__":
    unittest.main()
