"""Exercise the epoch 170 booking protocol without touching the live booking path."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import verification170_dispatch as dispatch


class Verification170Dispatch(unittest.TestCase):
    def test_launcher_binds_the_exact_read_only_path_and_reservation(self):
        attempt = dispatch.roster.ROOT / "attempt-1"
        admission = {"path": str(attempt / "ADMISSION.json"), "sha256": "a" * 64}
        exe = {"path": str(dispatch.SEAL.parent / "verification170")}
        argv = dispatch.launch_argv(attempt, admission, exe)
        self.assertIn("--slice=horizonaudit.slice", argv)
        self.assertIn("--property=CPUQuota=100%", argv)
        self.assertIn("--property=MemoryMax=2G", argv)
        self.assertIn("--property=MemorySwapMax=0", argv)
        self.assertIn("--property=TasksMax=96", argv)
        self.assertIn("--property=LimitFSIZE=4M", argv)
        self.assertIn("--property=PrivateNetwork=yes", argv)
        self.assertIn(f"--property=BindReadOnlyPaths={dispatch.ARCHIVE}:{attempt}/view/epoch-170.jet", argv)
        self.assertEqual(argv[-4:], [exe["path"], "run", admission["path"], admission["sha256"]])

    def test_physical_projection_preserves_legacy_and_native_ram_cpu(self):
        whole = dict(fits=False, home_margin=-100, ram_margin=512, available_home=50_000_000)
        disk = dict(required=20_000_000)
        cpu = dict(logical_cpus=64, worst_busy_micros=25_000_000, guarded_and_prepared_micros=5_000_000,
                   candidate_micros=dispatch.roster.CPU, native_caps={})
        fit = dispatch.physical_fit(whole, disk, cpu, 40_000_000)
        self.assertTrue(fit["fits"])
        self.assertEqual(fit["legacy"], dict(fits=False, home_margin=-100, ram_margin=512))
        self.assertEqual(fit["margin"], dict(home=20_000_000, ram=512, cpu=33_000_000))
        self.assertFalse(dispatch.physical_fit(whole, disk, cpu, 19_000_000)["fits"])
        self.assertFalse(dispatch.physical_fit(dict(whole, ram_margin=-1), disk, cpu, 40_000_000)["fits"])
        self.assertFalse(dispatch.physical_fit(whole, disk, dict(cpu, worst_busy_micros=63_000_000), 40_000_000)["fits"])
        with self.assertRaisesRegex(ValueError, "additional admission constraint"):
            dispatch.physical_fit(dict(whole, home_margin=1), disk, cpu, 40_000_000)

    @unittest.skipUnless(os.geteuid() == 0, "the sealed native scanner scope requires root")
    def test_exact_private_booking_and_admission_refusal(self):
        # Source qualification may run before the v2 package is sealed.
        # The previous scanner has the same read-only scope and early cgroup refusal.
        exe, _ = dispatch.roster.reference(dispatch.SEAL.parent.parent / "verification-tools-v1/verification170",
                                           document=False)
        with tempfile.TemporaryDirectory(prefix="verification170-static-fixture-", dir=dispatch.HERE) as folder:
            with patch.object(dispatch.roster, "ROOT", Path(folder)):
                attempt, booking = dispatch.new_booking(exe)
                self.assertEqual(dispatch.roster.booking(), (booking, attempt))
                with self.assertRaisesRegex(ValueError, "already held"):
                    dispatch.new_booking(exe)
                claim = dispatch.roster.reservation(booking, attempt, "booked")
                provider = {"sha256": "provider"}
                writer = {"sha256": "writer"}
                fleet = {"sha256": "fleet"}
                whole = dict(package=provider, writer=writer, fleet=fleet, fits=False, home_margin=-100, ram_margin=10,
                             available_home=10**12, private_verification170=claim, resource_credit_bytes=0)
                disk = dict(writes={dispatch.roster.FIELD: dispatch.roster.EVIDENCE}, required=10**9)
                cpu = dict(logical_cpus=64, worst_busy_micros=10_000_000, guarded_and_prepared_micros=20_000_000,
                           candidate_micros=dispatch.roster.CPU, native_caps={})
                with patch.object(dispatch, "current", return_value=(provider, writer)), \
                     patch.object(dispatch, "latest_fleet", return_value=fleet), \
                     patch.object(dispatch, "native_quote", return_value=dict(whole=whole, disk=disk)), \
                     patch.object(dispatch, "cpu_headroom", return_value=cpu), \
                     patch.object(dispatch, "native_limits", return_value={}), \
                     patch.object(dispatch, "member", return_value=({"sha256": "physical-compiler"}, None)):
                    bound_roster, quote = dispatch.quote_booking(provider, writer, attempt, booking)
                    self.assertEqual(quote["claim"], claim)
                    self.assertTrue(quote["fits"])
                    self.assertFalse(bound_roster["fits"])
                    self.assertEqual(quote["legacy"]["home_margin"], -100)
                    pin = dispatch.admit(attempt, booking, bound_roster, quote)
                    with self.assertRaisesRegex(ValueError, "does not fit"):
                        dispatch.admit(attempt, booking, bound_roster, dict(quote, fits=False))
                self.assertEqual(json.loads(Path(pin["path"]).read_bytes())["deployment"], exe)
                refusal = subprocess.run(dispatch.launch_argv(attempt, pin, exe)[-4:],
                                         capture_output=True, text=True, timeout=10, check=False)
                self.assertNotEqual(refusal.returncode, 0)
                self.assertIn("different private verification cgroup", refusal.stderr)
                self.assertFalse((attempt / "STARTED.json").exists())


if __name__ == "__main__":
    unittest.main()
