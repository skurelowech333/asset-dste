import unittest

from dste_asset.asset_mission_adapter import phase_fractions, split_seed
from dste_asset.mission_config import validate_mission


class MissionAdapterTests(unittest.TestCase):
    def test_default_phase_fractions(self):
        self.assertEqual(phase_fractions([{}, {}]), [0.0, 0.5, 1.0])

    def test_explicit_phase_fraction_splits_seed(self):
        seed = [[float(i), float(i), 0, 0, 0, 0, 0] for i in range(11)]
        chunks = split_seed(
            seed,
            [{"name": "first", "end_fraction": 0.25},
             {"name": "second", "end_fraction": 1.0}],
        )
        self.assertEqual(chunks[0][0][0], 0.0)
        self.assertEqual(chunks[0][-1][0], 2.0)
        self.assertEqual(chunks[1][0][0], 2.0)
        self.assertEqual(chunks[1][-1][0], 10.0)

    def test_phase_fraction_must_end_at_one(self):
        with self.assertRaises(ValueError):
            phase_fractions([{"end_fraction": 0.5}])

    def test_waypoint_and_path_constraint_schema(self):
        mission = {
            "model": {"type": "two_body", "options": {
                "mu_km3_s2": 398600.4418, "lstar_km": 7000.0}},
            "phases": [
                {"name": "a", "end_fraction": 1.0,
                 "final_state": [1, 0, 0, 0, 1, 0]},
            ],
            "constraints": {"path": [{
                "type": "state_box", "indices": [2],
                "lower": [-1], "upper": [1],
            }]},
        }
        validate_mission(mission)


if __name__ == "__main__":
    unittest.main()
