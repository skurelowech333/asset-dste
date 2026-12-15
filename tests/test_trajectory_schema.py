import copy
import json
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft7Validator

from trajectory_schema import from_dste, from_rows, validate_trajectory


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "dste-asset-trajectory-v1.schema.json"
ROWS = [[0, 1, 0, 0, 0, 1, 0], [1, 0.9, 0.1, 0, -0.1, 0.9, 0]]


class TrajectorySchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft7Validator.check_schema(schema)
        cls.validator = Draft7Validator(schema)
        cls.sample = from_rows(ROWS)

    def assert_schema_valid(self, document):
        errors = list(self.validator.iter_errors(document))
        self.assertEqual(errors, [], "\n".join(error.message for error in errors))

    def test_existing_producers_and_documented_example(self):
        self.assert_schema_valid(self.sample)
        self.assert_schema_valid(from_dste({
            "GM1": "398600.4418", "GM2": "4902.801",
            "lstar": "384400", "regime": "P2;type=CR3BP",
        }, ROWS))
        documentation = (ROOT / "docs" / "TRAJECTORY_INTERCHANGE_V1.md").read_text(
            encoding="utf-8"
        )
        example = documentation.split("```yaml", 1)[1].split("```", 1)[0]
        document = yaml.safe_load(example)
        self.assert_schema_valid(document)
        validate_trajectory(document)

    def test_legacy_and_multiple_segments(self):
        document = copy.deepcopy(self.sample)
        for field in ("epoch", "units", "normalization", "bodies", "dynamics"):
            del document["model"][field]
        del document["segments"][0]["id"]
        del document["segments"][0]["state_order"]
        del document["segments"][0]["continuity_to_next"]
        self.assert_schema_valid(document)
        for continuity in ("continuous", "jump_allowed", "not_applicable"):
            with self.subTest(continuity=continuity):
                document["segments"][0]["continuity_to_next"] = {
                    "velocity": continuity
                }
                document["segments"].append(copy.deepcopy(document["segments"][0]))
                self.assert_schema_valid(document)
                validate_trajectory(document)
                document["segments"].pop()

    def test_rejects_invalid_structure(self):
        cases = []
        document = copy.deepcopy(self.sample)
        del document["model"]["frame"]
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["state_order"] = ["y", "x", "z", "vx", "vy", "vz"]
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["samples"][0]["state"] = [1, 2, 3]
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["samples"][0]["t"] = "0"
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["samples"].pop()
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["continuity_to_next"]["velocity"] = "C1"
        cases.append(document)
        document = copy.deepcopy(self.sample)
        del document["model"]["units"]["time"]
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["model"]["normalization"]["tstar"] = 0
        cases.append(document)
        document = copy.deepcopy(self.sample)
        del document["model"]["normalization"]["vstar"]
        cases.append(document)
        document = copy.deepcopy(self.sample)
        document["segments"][0]["samples"][0]["control"] = [1, 2]
        cases.append(document)
        for index, document in enumerate(cases):
            with self.subTest(case=index):
                self.assertFalse(self.validator.is_valid(document))


if __name__ == "__main__":
    unittest.main()
