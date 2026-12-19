import unittest
from pathlib import Path

from dste_asset import Mission, TradeCase, TradeStudy, load_trajectory


ROOT = Path(__file__).resolve().parents[1]


class PublicApiTests(unittest.TestCase):
    def test_legacy_import_shims_reexport_package_api(self):
        from asset_api import Mission as LegacyMission
        from dste_asset.asset_api import Mission
        from dste_asset.mission_config import load_mission
        from mission_config import load_mission as legacy_load_mission

        self.assertIs(LegacyMission, Mission)
        self.assertIs(legacy_load_mission, load_mission)

    def test_load_trajectory_preserves_contract_metadata(self):
        trajectory = load_trajectory(ROOT / "examples/trajectory_cr3bp_v1.yaml")
        self.assertEqual(trajectory.document["schema"], "dste-asset-trajectory-v1")
        self.assertEqual(trajectory.document["model"]["type"], "earth_moon_cr3bp")
        self.assertEqual(len(trajectory.segments), 1)
        self.assertGreater(len(trajectory.rows), 2)

    def test_public_mission_and_trade_study_types(self):
        mission = Mission.create(
            model="earth_moon_cr3bp",
            seed=ROOT / "examples/trajectory_cr3bp_v1.yaml",
        )
        study = TradeStudy([TradeCase("nominal", mission)])
        self.assertEqual(study.cases[0].name, "nominal")
        self.assertEqual(mission.specification["model"]["type"], "earth_moon_cr3bp")


if __name__ == "__main__":
    unittest.main()
