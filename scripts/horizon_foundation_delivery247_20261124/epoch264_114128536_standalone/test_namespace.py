"""Parser regression against retained real evidence; never starts a fixture."""
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
NAMESPACE = runpy.run_path(str(HERE.parent / "epoch264_114128536_namespace.py"))


class KernelDenial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = Path("/var/lib/jetstreamer/horizon264-114121424-workerless-dec10-v1")
        raw = (base / "stdout").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == "30897921a50d580a62ecfa5701db5d7febfe54c6e3169e0a85dbcf8af246a7fd"
        receipt = json.loads(raw)
        cls.log = receipt["node_log"]
        cls.trace = (base / "consumed-fixture-root/receipts/exec.trace").read_text()
        assert hashlib.sha256(cls.trace.encode()).hexdigest() == receipt["exec_trace_sha256"]
        cls.executable = receipt["denied_bound_executable"]
        cls.root = Path(cls.executable).parents[2]
        cls.parse = staticmethod(NAMESPACE["denied_worker_exec"])

    def test_actual_previous_kernel_denial(self):
        self.assertEqual(self.parse(self.log, self.trace, self.root), self.executable)

    def test_different_kernel_path_rejected(self):
        with self.assertRaises(AssertionError):
            self.parse(self.log, self.trace.replace("/jetstreamer-historical-parent-", "/jetstreamer-historical-parent-other"), self.root)

    def test_missing_or_successful_exec_rejected(self):
        for trace in ("", self.trace.replace("= -1 EACCES (Permission denied)", "= 0")):
            with self.subTest(trace=trace[-30:]), self.assertRaises((AssertionError, ValueError)):
                self.parse(self.log, trace, self.root)

    def test_duplicate_exec_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(self.log, self.trace+self.trace, self.root)

    def test_trailing_error_or_wrong_root_rejected(self):
        for log,root in ((self.log+"unexpected output\n", self.root), (self.log, self.root/"other")):
            with self.subTest(root=str(root)), self.assertRaises(AssertionError):
                self.parse(log, self.trace, root)


if __name__ == "__main__":
    unittest.main()
