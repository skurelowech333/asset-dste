import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from dste_asset_cli import read_dste, read_seed, read_seed_csv, read_seed_json
from dste_asset.trajectory_schema import (
    CompatibilityError,
    TrajectoryModelContext,
    from_dste,
    from_rows,
    resolve_model_context,
    to_rows,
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
        document = validate_file(
            Path(__file__).resolve().parents[1]
            / "examples"
            / "trajectory_cr3bp_v1.yaml"
        )
        self.assertEqual(document["schema"], "dste-asset-trajectory-v1")

    def test_yaml_reader_rejects_incompatible_units_before_solve(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.yaml"
            document = from_rows(self.ROWS)
            document["model"]["units"]["position"] = "km"
            path.write_text(yaml.safe_dump(document), encoding="utf-8")
            with self.assertRaises(CompatibilityError):
                read_seed(path, {"model": {"type": "earth_moon_cr3bp"}})

    def test_model_context_resolves_against_mission(self):
        context = TrajectoryModelContext.from_document(from_rows(self.ROWS))
        resolved = resolve_model_context(
            context, {"type": "earth_moon_cr3bp"}
        )
        self.assertEqual(
            resolved["trajectory"]["normalization"]["type"],
            "nondimensional",
        )
        self.assertEqual(resolved["resolution"]["frame"], "trajectory")

    def test_model_context_rejects_mission_model_conflict(self):
        context = TrajectoryModelContext.from_document(from_rows(self.ROWS))
        with self.assertRaisesRegex(CompatibilityError, "model.type"):
            resolve_model_context(
                context,
                {
                    "type": "two_body",
                    "frame": "inertial",
                    "options": {
                        "mu_km3_s2": 398600.4418,
                        "lstar_km": 7000.0,
                    },
                },
            )

    def test_versioned_controls_are_preserved_in_solver_row_order(self):
        rows = [row + [0.1, 0.2, 0.3] for row in self.ROWS]
        document = from_rows(rows)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectory.yaml"
            path.write_text(yaml.safe_dump(document), encoding="utf-8")
            _, loaded_rows = read_seed(path)
        self.assertEqual(loaded_rows, rows)

    def test_versioned_controls_cannot_be_partial(self):
        document = from_rows(
            [self.ROWS[0] + [0.1, 0.2, 0.3], self.ROWS[1]]
        )
        with self.assertRaisesRegex(ValueError, "control"):
            to_rows(document)

    def test_impulsive_event_matches_segment_boundary(self):
        document = from_rows(self.ROWS)
        document["segments"] = [
            {
                "id": "before",
                "state_order": ["x", "y", "z", "vx", "vy", "vz"],
                "continuity_to_next": {
                    "time": "continuous",
                    "position": "continuous",
                    "velocity": "jump_allowed",
                    "mass": "continuous",
                },
                "events": [
                    {
                        "type": "impulsive_delta_v",
                        "delta_v": [0.1, 0.0, 0.0],
                        "units": "nondimensional",
                    }
                ],
                "samples": [
                    {"t": 0.0, "state": self.ROWS[0][1:]},
                    {"t": 1.0, "state": self.ROWS[1][1:]},
                ],
            },
            {
                "id": "after",
                "state_order": ["x", "y", "z", "vx", "vy", "vz"],
                "samples": [
                    {"t": 2.0, "state": [0.9, 0.1, 0.0, 0.0, 0.9, 0.0]},
                    {"t": 3.0, "state": [0.8, 0.2, 0.0, 0.0, 0.8, 0.0]},
                ],
            },
        ]
        validate_trajectory(document)

    def test_dste_yaml_json_normalized_rows_match(self):
        source = Path("examples/dste_lunar_transfer.dste.txt")
        dste_metadata, dste_rows = read_dste(source)
        document = from_dste(dste_metadata, dste_rows)
        with tempfile.TemporaryDirectory() as directory:
            json_path = Path(directory) / "trajectory.json"
            json_path.write_text(json.dumps(document), encoding="utf-8")
            _, json_rows = read_seed(json_path)
        self.assertEqual(json_rows, dste_rows)


if __name__ == "__main__":
    unittest.main()
