import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


SOURCE = (
    Path(__file__).parents[1]
    / "horizon_foundation_delivery247_20261124"
    / "epoch266_extension_overlap.py"
)
SPEC = importlib.util.spec_from_file_location("epoch266_extension_overlap", SOURCE)
OVERLAP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OVERLAP)


class ExtensionOverlapTest(unittest.TestCase):
    def fixture(self, window):
        image = {"path": str(window.image), "sha256": "a" * 64}
        scope = {
            "first_slot": 114_988_961,
            "last_slot": window.last_slot,
            "slot_count": window.slot_count,
            "receipt_bytes": 16 << 20,
            "memory_max_bytes": window.memory_bytes,
            "archive_copy_bytes": 0,
            "publication_authorized": False,
            "unit": window.unit,
            "image": image,
        }
        for key in (*window.drain_keys, *window.archive_keys, *window.manifest_keys):
            scope[key] = {"path": f"/example/{key}", "sha256": "b" * 64}
        scope["argv"] = [image["path"], window.command, scope[window.drain_keys[1]]["sha256"]]
        roster = {
            "schema": "foundation-epoch266-extension-overlap-roster-v1",
            "epoch": 266,
            "capacity": {
                "fits": True,
                "cpus": "9",
                "candidate_total_memory_bytes": window.memory_bytes,
                "candidate_disk_bytes": 16 << 20,
            },
            "epoch266_extension_overlap_quote": scope,
        }
        return roster, scope

    def test_window_quote_binds_executable_and_exact_19147_slot_span(self):
        window = OVERLAP.WINDOW_115013869
        roster, scope = self.fixture(window)
        self.assertEqual((scope["first_slot"], scope["last_slot"]), (114_988_961, 115_008_107))
        self.assertEqual(scope["slot_count"], 19_147)
        with patch.object(OVERLAP, "bound", return_value=roster), patch.object(
            OVERLAP, "binding", return_value=scope["image"],
        ):
            self.assertEqual(OVERLAP.scope_for({}, window), (roster, scope))
            scope["argv"][2] = "c" * 64
            with self.assertRaises(AssertionError):
                OVERLAP.scope_for({}, window)

    def test_prior_quote_cannot_cross_into_next_window(self):
        roster, scope = self.fixture(OVERLAP.PREVIOUS)
        with patch.object(OVERLAP, "bound", return_value=roster), patch.object(
            OVERLAP, "binding", return_value=scope["image"],
        ):
            self.assertEqual(OVERLAP.scope_for({}, OVERLAP.PREVIOUS), (roster, scope))
            with self.assertRaises(AssertionError):
                OVERLAP.scope_for({}, OVERLAP.WINDOW_115013869)

    def test_successor_quote_requires_exact_span_and_memory_cap(self):
        window = OVERLAP.WINDOW_115021104
        roster, scope = self.fixture(window)
        self.assertEqual((scope["first_slot"], scope["last_slot"]), (114_988_961, 115_013_869))
        self.assertEqual(scope["slot_count"], 24_909)
        with patch.object(OVERLAP, "bound", return_value=roster), patch.object(
            OVERLAP, "binding", return_value=scope["image"],
        ):
            self.assertEqual(OVERLAP.scope_for({}, window), (roster, scope))
            for key, value in (("last_slot", 115_021_104), ("memory_max_bytes", 2 << 30)):
                with patch.dict(scope, {key: value}), self.assertRaises(AssertionError):
                    OVERLAP.scope_for({}, window)
            with self.assertRaises(AssertionError):
                OVERLAP.scope_for({}, OVERLAP.WINDOW_115013869)

    def test_115057217_scope_requires_all_63284_positions_and_its_completion_hook(self):
        window = OVERLAP.WINDOW_115057217
        roster, scope = self.fixture(window)
        self.assertEqual((window.last_slot, window.slot_count), (115_052_244, 63_284))
        self.assertEqual(window.finish_unit, "qa-266-115057217-overlap-finish-v1.service")
        with patch.object(OVERLAP, "bound", return_value=roster), patch.object(
            OVERLAP, "binding", return_value=scope["image"],
        ):
            self.assertEqual(OVERLAP.scope_for({}, window), (roster, scope))
            for key, value in (("slot_count", 57_241), ("memory_max_bytes", 5 << 30),
                               ("unit", OVERLAP.WINDOW_115046201.unit)):
                with patch.dict(scope, {key: value}), self.assertRaises(AssertionError):
                    OVERLAP.scope_for({}, window)

    def test_completion_rejects_the_wrong_drain_and_publication_authority(self):
        window = OVERLAP.WINDOW_115013869
        _, scope = self.fixture(window)
        result = {
            **scope,
            "schema": window.result_schema,
            "epoch": 266,
            "normalized_sha256": "d" * 64,
            "original_epoch_root_still_required": True,
        }
        OVERLAP.validate_result(result, scope, window)
        for changes in (
            {"current_drain": scope["previous_drain"]},
            {"slot_count": 19_146},
            {"publication_authorized": True},
        ):
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                OVERLAP.validate_result({**result, **changes}, scope, window)


if __name__ == "__main__":
    unittest.main()
