import csv
import json
import tempfile
import unittest
from pathlib import Path

import dste_asset_cli


ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "examples" / "dste_lunar_transfer.dste.txt"


@unittest.skipUnless(SEED.exists(), "DSTE fixture not present")
class BridgeTests(unittest.TestCase):
    def test_dste_seed_is_valid_and_monotonic(self):
        metadata, rows = dste_asset_cli.read_dste(SEED)
        self.assertEqual(metadata["regime"].upper(), "P2;TYPE=CR3BP")
        self.assertEqual(len(rows[0]), 7)
        self.assertTrue(all(a[0] < b[0] for a, b in zip(rows, rows[1:])))

    def test_inspection_csv_preserves_state_columns(self):
        _, rows = dste_asset_cli.read_dste(SEED)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "seed.csv"
            dste_asset_cli.write_csv(output, rows)
            with output.open(newline="", encoding="utf-8") as stream:
                result = list(csv.reader(stream))
        self.assertEqual(result[0], ["t_nd", "x_nd", "y_nd", "z_nd",
                                     "vx_nd", "vy_nd", "vz_nd"])
        self.assertEqual(len(result) - 1, len(rows))

    def test_export_round_trip_keeps_states_and_writes_manifest(self):
        metadata, rows = dste_asset_cli.read_dste(SEED)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            asset_csv = directory / "solution.csv"
            dste_asset_cli.write_csv(asset_csv, rows[::100])
            output = directory / "solution.dste.txt"
            args = type("Args", (), {
                "template": SEED, "input": asset_csv, "output": output
            })()
            dste_asset_cli.export_dste(args)
            exported_metadata, exported_rows = dste_asset_cli.read_dste(output)
            manifest = json.loads(
                output.with_suffix(".manifest.json").read_text()
            )
        self.assertEqual(exported_metadata["regime"], metadata["regime"])
        self.assertEqual(len(exported_rows), len(rows[::100]))
        self.assertEqual(manifest["samples"], len(rows[::100]))


if __name__ == "__main__":
    unittest.main()
