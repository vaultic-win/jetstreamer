from copy import deepcopy
import importlib.util
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).parents[1] / "horizon_foundation_delivery247_20261124/epoch271_extraction_launch.py"
SPEC = importlib.util.spec_from_file_location("epoch271_extraction_launch", SCRIPT)
LAUNCHER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LAUNCHER)


class ExtractionQuoteTest(unittest.TestCase):
    def setUp(self):
        unit = LAUNCHER.CODEC_QUOTE_UNIT
        self.controller = {
            "Id": unit, "Type": "exec", "ActiveState": "active", "SubState": "running",
            "InvocationID": "ab" * 16, "MainPID": "100", "Job": "",
            "ControlGroup": f"/system.slice/{unit}", "AllowedCPUs": "104",
            "MemoryMax": str(LAUNCHER.QUOTE_MEMORY), "MemorySwapMax": "0",
        }
        self.cap = 210 << 30
        self.floor = 4 << 40
        self.image = {"path": str(LAUNCHER.IMAGE), "sha256": "a" * 64}
        base = LAUNCHER.OUTPUT / "epoch-271-with-verification-tail.jet"
        manifest = {"path": str(base) + ".segment.json", "sha256": "b" * 64}
        self.fit = {
            "schema": "foundation-epoch271-private-extraction-roster-v1",
            "epoch": 271, "controller": self.controller, "owners": {},
            "admission_issued": False,
            "capacity": {
                "fits": True, "cpus": "40 41 42 43 44 45 46 47",
                "candidate_total_memory_bytes": LAUNCHER.MEMORY + LAUNCHER.QUOTE_MEMORY,
                "candidate_disk_bytes": self.cap + LAUNCHER.RECEIPTS,
                "required_disk_bytes": self.floor + self.cap,
                "protected_existing_disk_bytes": self.floor - LAUNCHER.RECEIPTS,
            },
            "epoch271_extraction_quote": {
                "output_cap_bytes": self.cap, "minimum_free_bytes": self.floor,
                "cpus": LAUNCHER.CPUS, "uid": 1000, "memory_max_bytes": LAUNCHER.MEMORY,
                "receipt_scratch_maximum_bytes": LAUNCHER.RECEIPTS,
                "first_slot": 117_072_000, "last_slot": 117_503_999,
                "output_path": str(LAUNCHER.OUTPUT / "epoch-271.jet"),
                "unit": LAUNCHER.UNIT, "extractor": self.image, "archive_input_copy_bytes": 0,
                "publication_authorized": False, "admission_issued": False,
                "archive": {"path": str(base)}, "manifest": manifest,
                "argv": [
                    str(LAUNCHER.IMAGE), "--tail-v3", manifest["sha256"],
                    "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d",
                    str(self.cap), str(self.floor),
                ],
            },
        }

    def inspect(self, fit):
        image_info = SimpleNamespace(st_mode=stat.S_IFREG | 0o555, st_uid=0)
        with (
            patch.object(LAUNCHER, "sealed", return_value=fit),
            patch.object(LAUNCHER, "binding", return_value=self.image),
            patch.object(Path, "lstat", return_value=image_info),
            patch.object(Path, "resolve", return_value=LAUNCHER.IMAGE),
        ):
            return LAUNCHER.scope_for({})

    def test_codec_event_and_manual_fit_charge_the_same_extractor(self):
        event, event_scope = self.inspect(self.fit)
        self.assertEqual(event["capacity"]["candidate_total_memory_bytes"], (128 << 30) + (512 << 20))
        manual_fit = deepcopy(self.fit)
        manual_fit["controller"] = None
        manual_fit["capacity"]["candidate_total_memory_bytes"] = 128 << 30
        _, manual_scope = self.inspect(manual_fit)
        self.assertEqual(event_scope, manual_scope)

    def test_codec_event_rejects_missing_charge_or_wrong_owner(self):
        for key, value in (
            ("Id", "unrelated.service"), ("AllowedCPUs", "103"),
            ("MemoryMax", str(LAUNCHER.QUOTE_MEMORY * 2)), ("InvocationID", "bad"),
        ):
            with self.subTest(key=key):
                bad = deepcopy(self.fit)
                bad["controller"][key] = value
                with self.assertRaises(AssertionError):
                    self.inspect(bad)
        self.fit["capacity"]["candidate_total_memory_bytes"] = LAUNCHER.MEMORY
        with self.assertRaises(AssertionError):
            self.inspect(self.fit)

    def test_manual_fit_rejects_unbound_controller_charge(self):
        self.fit["controller"] = None
        with self.assertRaises(AssertionError):
            self.inspect(self.fit)

    def test_quote_rejects_a_different_native_cpu_group(self):
        self.fit["capacity"]["cpus"] = "40 41 42 43 44 45 46 48"
        with self.assertRaises(AssertionError):
            self.inspect(self.fit)

    def test_live_quote_controller_cannot_create_extraction_intent(self):
        self.fit["recorded_unix_seconds"] = int(time.time())
        stopped = {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
        with TemporaryDirectory() as directory:
            lock = Path(directory) / "cycle.lock"
            lock.touch()
            state = Path(directory) / "intent"
            with (
                patch.object(LAUNCHER, "scope_for", return_value=(self.fit, {})),
                patch.object(LAUNCHER, "LOCK", lock),
                patch.object(LAUNCHER, "STATE", state),
                patch.object(LAUNCHER, "properties", side_effect=[stopped, self.controller]),
            ):
                with self.assertRaisesRegex(AssertionError, "quote controller still active"):
                    LAUNCHER.launch({})
            self.assertFalse(state.exists())


if __name__ == "__main__":
    unittest.main()
