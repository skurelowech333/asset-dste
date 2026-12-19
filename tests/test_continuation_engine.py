import unittest

from dste_asset.continuation_engine import ContinuationEngine, ContinuationStage


class ContinuationEngineTests(unittest.TestCase):
    def test_passes_last_solution_to_next_stage(self):
        guesses = []

        def solve(value, guess):
            guesses.append(guess)
            return ContinuationStage(value, guess + value, 0.0, True)

        stages = ContinuationEngine([0.0, 0.5, 1.0]).run(2.0, solve)

        self.assertEqual(guesses, [2.0, 2.0, 2.5])
        self.assertEqual(stages[-1].solution, 3.5)

    def test_stop_policy_keeps_failed_stage_as_last_result(self):
        def solve(value, guess):
            return ContinuationStage(value, guess, 1.0, value < 0.5)

        stages = ContinuationEngine([0.0, 0.5, 1.0]).run(1.0, solve)

        self.assertEqual([stage.parameter for stage in stages], [0.0, 0.5])
        self.assertFalse(stages[-1].converged)

    def test_retry_policy_inserts_midpoint(self):
        attempted = []

        def solve(value, guess):
            attempted.append(value)
            return ContinuationStage(value, guess, 0.0, value <= 0.5)

        stages = ContinuationEngine(
            [0.0, 1.0],
            on_failure="retry_with_smaller_step",
            min_step=0.1,
            max_retries=4,
        ).run(1.0, solve)

        self.assertEqual(attempted[:3], [0.0, 1.0, 0.5])
        self.assertFalse(stages[-1].converged)


if __name__ == "__main__":
    unittest.main()
