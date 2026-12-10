import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("bank", Path(__file__).with_name("epoch264_114121424_bank.py"))
bank = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bank)


class HandoffTests(unittest.TestCase):
    def test_release_requires_exact_tested_artifact_and_source(self):
        native = dict(path="release.json", sha256="a" * 64)
        artifact = dict(path="native", sha256="b" * 64)
        operator = dict(native_release=native, revision="c" * 40)
        release = dict(roster=artifact, source_revision=operator["revision"])
        build = dict(tests_passed=True, artifact=artifact, source_revision=operator["revision"])
        bank.validate_release(native, operator, release, build)
        for field, value in [("tests_passed", False), ("artifact", {}), ("source_revision", "foreign")]:
            changed = copy.deepcopy(build)
            changed[field] = value
            with self.assertRaises(AssertionError):
                bank.validate_release(native, operator, release, changed)
        with self.assertRaises(AssertionError):
            bank.validate_release(dict(native, sha256="d" * 64), operator, release, build)

    def test_held_bootstraps_and_compiler_charged_without_double_booking_controller(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            for epoch, cap in [(230, 11 << 30), (264, 15 << 30)]:
                payload = base / str(epoch) / "payload" / "snapshot"
                payload.parent.mkdir(parents=True)
                payload.write_bytes(b"held")
                payload.chmod(0o400)
                st = payload.stat()
                (payload.parent.parent / "custody.json").write_text(json.dumps(dict(
                    epoch=epoch, remaining_ram_charge=cap, path=str(payload),
                    device=st.st_dev, inode=st.st_ino, bytes=st.st_size)))
            auxiliary = {bank.AUX_SERVICE: bank.AUX_LIMIT,
                         "qa-foundation-229-98979572-parent-build-dec10-v2.service": 28 << 30}
            with patch.object(bank, "RAM_STAGE", base), \
                 patch.object(bank, "auxiliary_owners", return_value=auxiliary), \
                 patch.object(bank, "ref", side_effect=lambda p: p), \
                 patch.object(bank, "bound", side_effect=lambda p: json.loads(p.read_bytes())), \
                 patch.object(Path, "glob", return_value=[]):
                charge = bank.charge_auxiliary(set(range(42, 47)), {bank.AUX_SERVICE})
                self.assertEqual(charge, (26 + 28) << 30)
                self.assertEqual(bank.charge_auxiliary(set(range(42, 47))), charge + bank.AUX_LIMIT)
                with self.assertRaises(AssertionError):
                    bank.charge_auxiliary(set(range(42, 48)))

    def test_compiler_must_keep_its_exact_cpu_and_no_swap_envelope(self):
        unit = "qa-foundation-229-98979572-parent-build-dec10-v2.service"
        inactive = dict(ActiveState="inactive", MainPID="0")
        owner = dict(ActiveState="active", MainPID="123", InvocationID="1" * 32,
                     MemoryMax=str(28 << 30), MemorySwapMax="0", AllowedCPUs="20-21")
        def props(name):
            return owner if name == unit else inactive
        with patch.object(bank, "properties", side_effect=props), \
             patch.object(bank.subprocess, "check_output", return_value=unit + " loaded active running\n"):
            self.assertEqual(bank.auxiliary_owners(), {unit: 28 << 30})
            for key, value in [("AllowedCPUs", "32-33"), ("MemorySwapMax", "1"), ("MemoryMax", str(41 << 30))]:
                old = owner[key]
                owner[key] = value
                with self.assertRaises(AssertionError):
                    bank.auxiliary_owners()
                owner[key] = old


if __name__ == "__main__":
    unittest.main()
