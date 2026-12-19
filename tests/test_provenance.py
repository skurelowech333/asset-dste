import json
import tempfile
import unittest
from pathlib import Path

from dste_asset.provenance import build_manifest, sha256_file, write_manifest


class ProvenanceTests(unittest.TestCase):
    def test_manifest_records_seed_hash_and_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            seed = root / "seed.txt"
            seed.write_text("seed\n", encoding="utf-8")
            (root / "solution.csv").write_text("time,x\n", encoding="utf-8")
            manifest = build_manifest(
                output_dir=root,
                mission={"model": {"type": "earth_moon_cr3bp"}},
                mission_path=None,
                report={"result_classification": "CONVERGED_VALID"},
                seed_path=seed,
            )
            self.assertEqual(manifest["seed"]["sha256"], sha256_file(seed))
            self.assertIn("solution.csv", manifest["artifacts"])

    def test_manifest_is_json_serializable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "run.manifest.json"
            write_manifest(path, {"schema_version": 1})
            self.assertEqual(json.loads(path.read_text())["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
