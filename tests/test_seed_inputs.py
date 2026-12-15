import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from dste_asset_cli import read_seed, read_seed_csv, read_seed_json
from trajectory_schema import (
    from_dste,
    from_rows,
    validate_file,
    validate_trajectory,
    yaml,
)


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

    def test_versioned_interchange_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.json"
            path.write_text(json.dumps(from_rows(self.ROWS)), encoding="utf-8")
            metadata, rows = read_seed_json(path)
        self.assertEqual(metadata, {})
        self.assertEqual(rows, self.ROWS)

    def test_versioned_interchange_requires_explicit_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.json"
            document = from_rows(self.ROWS)
            del document["model"]["frame"]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "model.frame"):
                read_seed_json(path)

    def test_legacy_versioned_document_without_new_metadata_still_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.json"
            document = from_rows(self.ROWS)
            for key in ("epoch", "normalization", "bodies", "dynamics"):
                del document["model"][key]
            path.write_text(json.dumps(document), encoding="utf-8")
            _, rows = read_seed_json(path)
        self.assertEqual(rows, self.ROWS)

    @unittest.skipUnless(yaml is not None, "PyYAML is not installed")
    def test_versioned_yaml_interchange_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.yaml"
            path.write_text(yaml.safe_dump(from_rows(self.ROWS)), encoding="utf-8")
            metadata, rows = read_seed(path)
        self.assertEqual(metadata, {})
        self.assertEqual(rows, self.ROWS)

    def test_segment_boundary_semantics_are_preserved(self):
        document = from_rows(self.ROWS)
        document["segments"][0]["continuity_to_next"]["velocity"] = "jump_allowed"
        validate_trajectory(document)
        document["segments"][0]["continuity_to_next"]["velocity"] = "invalid"
        with self.assertRaisesRegex(ValueError, "continuity_to_next.velocity"):
            validate_trajectory(document)

    def test_dste_metadata_conversion_keeps_available_values(self):
        document = from_dste({
            "GM1": "398600.4418",
            "GM2": "4902.801",
            "lstar": "384400.0",
            "regime": "P2;type=CR3BP",
            "JC": "3.17",
        }, self.ROWS)
        self.assertEqual(document["model"]["normalization"]["lstar"], 384400.0)
        self.assertEqual(document["model"]["bodies"]["primary"]["name"], None)
        self.assertEqual(document["model"]["dynamics"]["type"], "cr3bp")

    @unittest.skipUnless(
        importlib.util.find_spec("jsonschema"),
        "jsonschema is not installed",
    )
    def test_formal_schema_accepts_yaml_example(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.yaml"
            path.write_text(yaml.safe_dump(from_rows(self.ROWS)), encoding="utf-8")
            document = validate_file(path)
        self.assertEqual(document["schema"], "dste-asset-trajectory-v1")


if __name__ == "__main__":
    unittest.main()
