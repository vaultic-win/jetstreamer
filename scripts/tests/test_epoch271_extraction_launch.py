from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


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

    def test_extraction_result_accepts_only_documented_prefix_and_one_json_result(self):
        prefix = (b"operation=segment_source_validation epoch=271 phase=bucket_decode_progress"
                  b" timestamp_unix_millis=12 elapsed_millis=3 decoded_buckets=2 decoded_slots=256"
                  b" last_progress_millis=2 since_progress_millis=1 observational_only=true\n")
        result = b'{"epoch":271,"candidate_bytes":431}'
        expected = {"epoch": 271, "candidate_bytes": 431}
        self.assertEqual(LAUNCHER.extraction_result(result), (expected, False))
        self.assertEqual(LAUNCHER.extraction_result(prefix + prefix + result), (expected, True))
        for raw in (prefix, prefix.replace(b"epoch=271", b"epoch=272") + result, prefix + result + result):
            with self.subTest(raw=raw), self.assertRaises(json.JSONDecodeError):
                LAUNCHER.extraction_result(raw)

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

    def test_codec_event_reads_only_after_controller_drains(self):
        path = LAUNCHER.BASE / ("horizon262-foundation-roster-271-codec-extraction-" + "ab" * 16) / "roster.json"
        stopped = {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
        calls = Mock()
        calls.properties.side_effect = [self.controller, stopped]
        calls.binding.return_value = {"path": str(path), "sha256": "a" * 64}
        calls.sealed.return_value = self.fit
        with (
            patch.object(LAUNCHER, "properties", calls.properties),
            patch.object(LAUNCHER, "binding", calls.binding),
            patch.object(LAUNCHER, "sealed", calls.sealed),
            patch.object(LAUNCHER, "launch", calls.launch),
            patch.object(time, "sleep"),
        ):
            self.assertEqual(LAUNCHER.codec_event(path), calls.launch.return_value)
        self.assertEqual([call[0] for call in calls.mock_calls],
                         ["properties", "properties", "binding", "sealed", "launch"])
        calls.launch.assert_called_once_with(calls.binding.return_value, wait_for_lock=True)

    def test_codec_event_refuses_a_failed_controller_or_capacity(self):
        path = LAUNCHER.BASE / ("horizon262-foundation-roster-271-codec-extraction-" + "ab" * 16) / "roster.json"
        stopped = {"ActiveState": "failed", "MainPID": "0", "ControlGroup": "", "Job": ""}
        with (
            patch.object(LAUNCHER, "properties", return_value=stopped),
            patch.object(LAUNCHER, "binding") as bind,
            patch.object(LAUNCHER, "launch") as launch,
        ):
            with self.assertRaisesRegex(AssertionError, "quote controller failed"):
                LAUNCHER.codec_event(path)
            bind.assert_not_called()
            launch.assert_not_called()
        self.fit["capacity"].update(fits=False, disk_shortfall_bytes=17, memory_shortfall_bytes=0)
        with (
            patch.object(LAUNCHER, "properties", return_value=stopped | {"ActiveState": "inactive"}),
            patch.object(LAUNCHER, "binding"),
            patch.object(LAUNCHER, "sealed", return_value=self.fit),
            patch.object(LAUNCHER, "launch") as launch,
        ):
            with self.assertRaisesRegex(AssertionError, "HOME 17 bytes, RAM 0 bytes"):
                LAUNCHER.codec_event(path)
            launch.assert_not_called()

    def test_codec_event_census_rejects_an_owner_or_guard_change(self):
        self.fit["owners"] = {"horizon-other-owner.service": {}}
        self.fit["periodic_guards"] = {"263": {
            "unit": "horizon-guard.service", "timer": "horizon-guard.timer",
            "timer_invocation_id": "ab" * 16,
        }}
        timer = {"ActiveState": "active", "InvocationID": "ab" * 16,
                 "Unit": "horizon-guard.service"}
        expected = "\n".join(f"{unit} loaded active running" for unit in (
            "horizon-other-owner.service", "horizon-guard.service", LAUNCHER.CODEC_APPLY_UNIT,
        ))
        with (
            patch.object(LAUNCHER.subprocess, "check_output", return_value=expected) as listed,
            patch.object(LAUNCHER, "properties", return_value=timer) as state,
        ):
            LAUNCHER.verify_owner_census(self.fit)
            state.return_value = timer | {"InvocationID": "cd" * 16}
            with self.assertRaisesRegex(AssertionError, "peer guard changed"):
                LAUNCHER.verify_owner_census(self.fit)
            listed.return_value = expected + "\nfoundation-new-owner.service loaded active running"
            with self.assertRaisesRegex(AssertionError, "owner census changed"):
                LAUNCHER.verify_owner_census(self.fit)


if __name__ == "__main__":
    unittest.main()
