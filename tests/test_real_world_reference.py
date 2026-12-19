"""Acceptance checks for the NASA/JPL Horizons CR3BP reference fixture."""

from __future__ import annotations

import csv
import math
import unittest
from pathlib import Path

from dste_asset_cli import read_seed
from dste_asset.mission_config import load_mission
from dste_asset.trajectory_schema import validate_file


ROOT = Path(__file__).resolve().parents[1]
TRAJECTORY = ROOT / "examples" / "trajectory_apollo11_horizons_v1.yaml"
MISSION = ROOT / "examples" / "mission_apollo11_horizons.yaml"
HORIZONS_MOON_CENTER = (
    ROOT / "examples" / "nasa_horizons_apollo11_moon_center_1969.txt"
)


class RealWorldReferenceTests(unittest.TestCase):
    def test_horizons_fixture_is_cr3bp_ready(self):
        document = validate_file(TRAJECTORY, formal=True)
        self.assertEqual(document["model"]["type"], "earth_moon_cr3bp")
        self.assertEqual(document["model"]["frame"], "CR3BP rotating")
        self.assertEqual(document["model"]["dynamics"]["type"], "cr3bp")
        self.assertEqual(document["metadata"]["source"], "NASA/JPL Horizons")
        self.assertGreaterEqual(len(document["segments"][0]["samples"]), 50)

        samples = document["segments"][0]["samples"]
        times = [sample["t"] for sample in samples]
        self.assertTrue(all(a < b for a, b in zip(times, times[1:])))
        self.assertTrue(
            all(math.isfinite(value) for sample in samples for value in sample["state"])
        )

    def test_mission_resolves_external_reference_without_legacy_metadata(self):
        mission = load_mission(MISSION)
        metadata, rows = read_seed(TRAJECTORY, mission)
        self.assertEqual(len(rows), 80)
        self.assertEqual(metadata["source"], "NASA/JPL Horizons")
        self.assertEqual(rows[0][0], 0.0)
        self.assertGreater(rows[-1][0], 0.7)

    def test_horizons_moon_center_data_contains_lunar_flyby(self):
        ranges_km = []
        lines = HORIZONS_MOON_CENTER.read_text(encoding="utf-8").splitlines()
        for line in lines[lines.index("$$SOE") + 1:lines.index("$$EOE")]:
            fields = next(csv.reader([line]))
            if len(fields) >= 10:
                ranges_km.append(float(fields[9]))
        self.assertGreater(len(ranges_km), 10)
        self.assertLess(min(ranges_km), 20000.0)
        self.assertGreater(min(ranges_km), 1000.0)


if __name__ == "__main__":
    unittest.main()
