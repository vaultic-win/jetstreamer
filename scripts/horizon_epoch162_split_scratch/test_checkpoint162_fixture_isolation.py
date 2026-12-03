"""Check epoch 162's rehearsal lock and live evidence without using the campaign lock."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualify_thirteenth162 as fixture
import thirteenth162_turnover as turnover


class Rehearsal(unittest.TestCase):
    head = {"path": "/inert/fleet.json", "sha256": "a" * 64}
    timer = "horizon-observer-inert.timer"
    clock = dict(Id=timer, InvocationID="b" * 32, ActiveState="active", SubState="waiting",
                 NextElapseUSecRealtime="Thu 2026-12-03 07:48:08 UTC")
    current = (12, Path("/inert/price"), "price", 15, "owner", {"new": "actor"}, "ready")

    def setUp(self):
        work = self.enterContext(tempfile.TemporaryDirectory())
        self.deploy = SimpleNamespace(c=SimpleNamespace(base=Path(work), name="inert"), validate=Mock())
        self.saved = Mock(return_value={"path": "/inert/QUALIFICATION.json", "sha256": "c" * 64})
        self.events = []
        self.live_writer = Mock()
        self.heads = Mock(return_value=self.head)
        self.clocks = Mock(return_value=self.clock)
        self.report = dict(cutover=dict(source_clock=self.clock, end_clock=self.clock),
                           physical_price=dict(fits=True, home_margin=8, ram_margin=9, guard_floor=10))
        self.rehearse = Mock(return_value=self.report)
        self.enterContext(patch.multiple(
            fixture, rehearsal_mounts=self.mounts, rehearse=self.rehearse, latest_fleet=self.heads,
            observer_timer=Mock(return_value=self.timer), observer_clock=self.clocks,
            incumbent_writer=self.live_writer, save=self.saved,
        ))
        self.parents = self.enterContext(patch.object(fixture.shared, "current", return_value=self.current))

    @contextmanager
    def mounts(self, path):
        self.events.append("private")
        yield Path("/inert/tmp")
        self.events.append("original")

    def test_success_checks_live_evidence_after_restoring_original_mounts(self):
        def capture(path, proof):
            self.assertEqual(self.events, ["private", "original"])
            self.assertEqual(proof["clock"], self.clock)
            return dict(path=str(path), sha256="c" * 64)

        self.saved.side_effect = capture
        self.assertTrue(fixture.qualify(self.deploy, self.current)["fits"])
        self.assertEqual(self.live_writer.call_count, 2)
        self.deploy.validate.assert_called_once()

    def test_crossed_observation_refuses_without_a_proof(self):
        for key, proposal in (
            ("heads", dict(self.head, sha256="d" * 64)),
            ("clocks", dict(self.clock, InvocationID="e" * 32)),
        ):
            with self.subTest(key=key):
                observed = getattr(self, key)
                observed.side_effect = [observed.return_value, proposal]
                with self.assertRaisesRegex(ValueError, "crossed the observation clock"):
                    fixture.qualify(self.deploy, self.current)
                observed.side_effect = None
        self.saved.assert_not_called()

    def test_changed_parent_refuses_without_a_proof(self):
        self.parents.return_value = ("a concurrent provider",)
        with self.assertRaisesRegex(ValueError, "parents advanced"):
            fixture.qualify(self.deploy, self.current)
        self.saved.assert_not_called()

    def test_changed_writer_refuses_without_a_proof(self):
        self.live_writer.side_effect = [None, ValueError("incumbent checkpoint writer changed")]
        with self.assertRaisesRegex(ValueError, "incumbent checkpoint writer changed"):
            fixture.qualify(self.deploy, self.current)
        self.saved.assert_not_called()


class NativeLock(unittest.TestCase):
    @unittest.skipUnless(os.geteuid() == 0 and not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"),
                         "requires an isolated root mount namespace")
    def test_shadow_lock_remains_available_while_original_is_held(self):
        with tempfile.TemporaryDirectory(dir="/run") as directory:
            operation = Path(directory) / "operation.lock"
            operation.touch(mode=0o600)
            original = operation.stat()
            with patch.object(turnover.shared, "LOCK", operation):
                with turnover.production_lock(), fixture.rehearsal_mounts(operation) as scratch:
                    private = scratch / operation.name
                    fixture.require_shadow(operation, private)
                    with operation.open("rb") as lock:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    foreign = scratch / "foreign.lock"
                    foreign.touch()
                    with self.assertRaisesRegex(ValueError, "lacks its private operation lock"):
                        fixture.require_shadow(operation, foreign)
                    with self.assertRaisesRegex(ValueError, "use the production operation lock"):
                        with turnover.production_lock():
                            self.fail("shadow lock accepted for issuance")
                    # The existing cutover exercise projects a second lock
                    # temporarily and restores the rehearsal's binding.
                    fixture.mount("--bind", foreign, operation)
                    try:
                        fixture.require_shadow(operation, foreign)
                    finally:
                        fixture.unmount(operation)
                    fixture.require_shadow(operation, private)
                self.assertTrue(os.path.samestat(operation.stat(), original))


class IssuedProof(unittest.TestCase):
    def test_existing_package_uses_its_published_revision(self):
        contract = SimpleNamespace(name="inert", indexes="indexes", interface="interface")
        current = (12, Path("/inert/price"))
        ledger = dict(inert162_interface="interface", inert162_indexes="indexes",
                      inert162_revision="b" * 40)
        with patch.object(turnover, "reference"), patch.object(turnover, "bind", return_value=ledger), \
             patch.object(turnover, "git") as ancestry:
            self.assertEqual(turnover.installed_revision(current, contract, "a" * 40), "b" * 40)
            ancestry.assert_called_once()
            ledger["inert162_indexes"] = "foreign"
            with self.assertRaisesRegex(ValueError, "different installed checkpoint indexes"):
                turnover.installed_revision(current, contract, "a" * 40)


if __name__ == "__main__":
    unittest.main()
