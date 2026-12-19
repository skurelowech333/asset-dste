import unittest

from dste_asset.model_adapters import MODEL_ADAPTERS, get_model_adapter


class ModelAdapterTests(unittest.TestCase):
    def test_registry_contains_supported_models(self):
        self.assertEqual(
            set(MODEL_ADAPTERS),
            {"earth_moon_cr3bp", "two_body", "eppr", "nbody"},
        )

    def test_eppr_requires_ephemeris_configuration(self):
        with self.assertRaises(ValueError):
            get_model_adapter("eppr").validate_options({})

    def test_unknown_model_has_actionable_error(self):
        with self.assertRaisesRegex(ValueError, "Unsupported model"):
            get_model_adapter("made_up_model")

    def test_ephemeris_capabilities_are_explicit(self):
        self.assertTrue(get_model_adapter("eppr").is_ephemeris)
        self.assertTrue(get_model_adapter("nbody").supports_dynamics_continuation)
        self.assertFalse(get_model_adapter("two_body").is_ephemeris)

    def test_dste_terminal_target_is_model_independent(self):
        rows = [[0.0, 1, 2, 3, 4, 5, 6], [1.0, 7, 8, 9, 10, 11, 12]]
        target = get_model_adapter("eppr").resolve_target_state(
            "dste-terminal", rows, {}
        )
        self.assertEqual(target, [7, 8, 9, 10, 11, 12])

    def test_adapter_diagnostics_identify_native_frame(self):
        diagnostics = get_model_adapter("eppr").diagnostics({"options": {}})
        self.assertEqual(diagnostics["native_frame"], "eppr")
        self.assertTrue(diagnostics["is_ephemeris"])


if __name__ == "__main__":
    unittest.main()
