"""Metadata-only regressions for the guard's (PID, VMA-count) worker records."""
import ast
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest


class WorkerIdentity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="229-worker-metadata-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proc = self.root / "proc" / "709295"
        self.proc.mkdir(parents=True)
        self.state = self.root / "state"
        (self.state / "guard-receipts").mkdir(parents=True)
        self.unit = "fixture-only.service"
        image = self.root / "historical-worker"
        image.write_bytes(b"metadata fixture; never executed")
        (self.proc / "exe").symlink_to(image)
        (self.proc / "cgroup").write_text(f"0::/system.slice/{self.unit}\n")
        fields = ["S"] + ["0"] * 18 + ["5802127"] + ["0"] * 20
        (self.proc / "stat").write_text("709295 (historical-worker) " + " ".join(fields))
        self.sha = hashlib.sha256(image.read_bytes()).hexdigest()
        self.ns = dict(hashlib=hashlib, json=json, os=os, UNIT=self.unit, STATE=self.state,
                       Path=lambda value: self.root / "proc" if str(value) == "/proc" else Path(value),
                       STARTUP={"path": "fixture-startup"}, GUARD="fixture-guard",
                       runpy=SimpleNamespace(run_path=lambda _: {"native": SimpleNamespace(completed_sample=lambda *args: True)}))
        source = Path(__file__).with_name("launch.py")
        tree = ast.parse(source.read_text())
        functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)
                     and n.name in {"worker_start_ticks", "checked_worker_identity", "exact_worker"}]
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), "exec"), self.ns)
        self.sample = {"producer_invocation_id": "d" * 32, "workers": [[709295, 59]],
                       "plan_sha256": "c" * 64, "producer": {"pid": 709233},
                       "guard_sha256": "b" * 64, "producer_stop_enabled": True,
                       "trip_reason": None, "guard_invocation_id": "a" * 32}
        self.profile = {"worker": {"sha256": self.sha}, "guard": {"sha256": "b" * 64}}

    def observe(self):
        import json
        path = self.state / "guard-receipts/sample-fixture.json"
        if path.exists():
            path.unlink()
        path.write_text(json.dumps(self.sample))
        return self.ns["exact_worker"]({"reference": lambda p: {"path": str(p)}},
                                        {"sha256": "c" * 64}, self.profile, 709233, "d" * 32)

    def test_guard_vma_count_is_not_a_process_start_time(self):
        self.assertNotEqual(self.sample["workers"][0][1], 5802127)
        self.assertIsNotNone(self.observe())

    def test_pid_reuse_during_image_check_is_rejected(self):
        ticks = iter([5802127, 5802128])
        self.ns["worker_start_ticks"] = lambda _: next(ticks)
        with self.assertRaises(AssertionError):
            self.observe()

    def test_wrong_image_and_foreign_cgroup_are_rejected(self):
        self.profile["worker"]["sha256"] = "0" * 64
        with self.assertRaises(AssertionError):
            self.observe()
        self.profile["worker"]["sha256"] = self.sha
        (self.proc / "cgroup").write_text("0::/system.slice/foreign.service\n")
        with self.assertRaises(AssertionError):
            self.observe()

    def test_wrong_parent_guard_and_plan_are_rejected(self):
        for key, value in [("producer", {"pid": 1}), ("guard_sha256", "0" * 64),
                           ("plan_sha256", "0" * 64), ("workers", [[709295, 59], [709296, 60]])]:
            original = self.sample[key]
            self.sample[key] = value
            with self.assertRaises(AssertionError, msg=key):
                self.observe()
            self.sample[key] = original

    def test_unfinished_guard_and_vanished_worker_are_not_accepted(self):
        self.ns["runpy"] = SimpleNamespace(run_path=lambda _: {"native": SimpleNamespace(completed_sample=lambda *args: False)})
        self.assertIsNone(self.observe())
        (self.proc / "stat").unlink()
        self.assertIsNone(self.observe())


if __name__ == "__main__":
    unittest.main()
