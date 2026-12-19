import json
import tempfile
import unittest
from pathlib import Path

from dste_asset.mission_config import (
    load_mission,
    resolve_seed_path,
    validate_mission,
    write_mission,
)


class MissionConfigTests(unittest.TestCase):
    def base_mission(self):
        return {
            "schema": "dste-asset-mission-v1",
            "seed": {"path": "seed.csv", "format": "csv"},
            "model": {
                "type": "earth_moon_cr3bp",
                "state": ["x", "y", "z", "vx", "vy", "vz"],
                "controls": ["ux", "uy", "uz"],
            },
            "phases": [{"name": "transfer", "segments": 20}],
            "target": {"type": "none"},
        }

    def test_json_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mission.json"
            write_mission(path, self.base_mission())
            loaded = load_mission(path)
        self.assertEqual(loaded["model"]["type"], "earth_moon_cr3bp")
        self.assertEqual(loaded["phases"][0]["segments"], 20)

    def test_yaml_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mission.yaml"
            write_mission(path, self.base_mission())
            loaded = load_mission(path)
        self.assertEqual(loaded["seed"]["format"], "csv")
        self.assertEqual(loaded["target"]["type"], "none")

    def test_seed_path_is_relative_to_mission_file(self):
        with tempfile.TemporaryDirectory() as directory:
            mission_path = Path(directory) / "cases" / "mission.json"
            mission_path.parent.mkdir()
            mission = self.base_mission()
            mission["seed"]["path"] = "../seed.csv"
            write_mission(mission_path, mission)
            loaded = load_mission(mission_path)
            resolved = resolve_seed_path(mission_path, loaded)
        self.assertEqual(resolved, Path(directory) / "seed.csv")

    def test_user_state_requires_six_values(self):
        mission = self.base_mission()
        mission["target"] = {"type": "user-state", "options": {"state": [0, 1]}}
        with self.assertRaisesRegex(ValueError, "six values"):
            validate_mission(mission)

    def test_path_bounds_require_matching_lengths(self):
        mission = self.base_mission()
        mission["constraints"] = {
            "path": [{
                "type": "state_box",
                "indices": [0, 1],
                "lower": [0],
                "upper": [1, 1],
            }]
        }
        with self.assertRaisesRegex(ValueError, "lower bound length"):
            validate_mission(mission)

    def test_json_output_is_readable_by_standard_library(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mission.json"
            write_mission(path, self.base_mission())
            data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "dste-asset-mission-v1")


if __name__ == "__main__":
    unittest.main()
