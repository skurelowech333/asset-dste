import tempfile
import unittest
from pathlib import Path

from dste_asset.asset_api import Mission
from dste_asset.mission_config import load_mission


class AssetApiTests(unittest.TestCase):
    def test_builder_exports_valid_mission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mission_path = (
                Mission.create(model="two_body", seed="seed.csv", segments=40)
                .set_model_options(mu_km3_s2=398600.4418, lstar_km=7000.0)
                .set_target_state([1, 0, 0, 0, 1, 0])
                .set_position_bound(2.0)
                .set_control_limit(0.001)
                .add_objective("control", 1.0)
                .add_objective("seed_tracking", 0.1)
                .save(root / "mission.yaml")
            )

            mission = load_mission(mission_path)

        self.assertEqual(mission["model"]["type"], "two_body")
        self.assertEqual(mission["phases"][0]["segments"], 40)
        self.assertEqual(mission["target"]["options"]["state"], [1.0, 0.0, 0.0, 0.0, 1.0, 0.0])
        self.assertEqual(len(mission["objective"]["terms"]), 2)

    def test_continuation_is_expressed_in_schema(self):
        mission = Mission.create(model="eppr").set_dynamics_continuation(
            [0.0, 0.5, 1.0]
        )
        self.assertEqual(
            mission.to_dict()["continuation"]["dynamics"]["values"],
            [0.0, 0.5, 1.0],
        )

    def test_script_requires_saved_mission(self):
        with self.assertRaises(ValueError):
            Mission.create().export_script("run_generated.py")


if __name__ == "__main__":
    unittest.main()
