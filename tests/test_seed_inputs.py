import csv
import json
import tempfile
import unittest
from pathlib import Path

from dste_asset_cli import read_seed, read_seed_csv, read_seed_json


class SeedInputTests(unittest.TestCase):
    ROWS = [
        [0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0],
        [1.0, 0.9, 0.1, 0.0, -0.1, 0.9, 0.0],
    ]

    def test_csv_seed_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "seed.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["t_nd", "x_nd", "y_nd", "z_nd",
                                 "vx_nd", "vy_nd", "vz_nd"])
                writer.writerows(self.ROWS)
            metadata, rows = read_seed_csv(path)
        self.assertEqual(metadata, {})
        self.assertEqual(rows, self.ROWS)

    def test_json_seed_reader_accepts_named_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "seed.json"
            named = [{
                key: value for key, value in zip(
                    ["t_nd", "x_nd", "y_nd", "z_nd", "vx_nd", "vy_nd", "vz_nd"],
                    row,
                )
            } for row in self.ROWS]
            path.write_text(json.dumps({"trajectory": named}), encoding="utf-8")
            _, rows = read_seed_json(path)
        self.assertEqual(rows, self.ROWS)

    def test_json_seed_reader_rejects_nonmonotonic_time(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "seed.json"
            path.write_text(json.dumps({"trajectory": [self.ROWS[1], self.ROWS[0]]}),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "strictly increasing"):
                read_seed_json(path)

    def test_read_seed_uses_mission_format_over_suffix(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "seed.data"
            path.write_text(json.dumps({"trajectory": self.ROWS}), encoding="utf-8")
            _, rows = read_seed(path, {"seed": {"format": "json"}})
        self.assertEqual(rows, self.ROWS)


if __name__ == "__main__":
    unittest.main()
