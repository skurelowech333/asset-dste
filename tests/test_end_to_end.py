import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from dste_asset.mission_runner import run_mission


ROOT = Path(__file__).resolve().parents[1]
MISSION = ROOT / "examples" / "mission_cr3bp_continuation.yaml"
SEED = ROOT / "L1transfer_traj.dste.txt"


@unittest.skipUnless(
    MISSION.exists() and SEED.exists(), "DSTE integration fixtures not present"
)
class EndToEndTests(unittest.TestCase):
    def test_dste_to_asset_pipeline(self):
        """Exercise seed conversion, ASSET, plots, and DSTE export together."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "integration_run"
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    report = run_mission(MISSION, output_dir=output)
            except RuntimeError as exc:
                if "Could not import ASSET" in str(exc):
                    self.skipTest(str(exc))
                raise

            required = [
                "seed.csv",
                "solution.csv",
                "solution.report.json",
                "solution_dense.csv",
                "asset_solution.dste.txt",
                "asset_solution.dste.controls.csv",
                "asset_solution.dste.manifest.json",
                "plots/trajectory_comparison.png",
                "plots/state_comparison.png",
                "plots/asset_controls.png",
            ]
            missing = [name for name in required if not (output / name).is_file()]
            self.assertEqual(missing, [])

            disk_report = json.loads(
                (output / "solution.report.json").read_text(encoding="utf-8")
            )
            self.assertEqual(report["result_classification"], "CONVERGED_VALID")
            self.assertTrue(report["solver_converged"])
            self.assertEqual(disk_report["result_classification"], "CONVERGED_VALID")
            self.assertLess(disk_report["terminal_target_residual_nd"], 1.0e-8)
            self.assertFalse(disk_report["position_bound_auto_relaxed"])


if __name__ == "__main__":
    unittest.main()
