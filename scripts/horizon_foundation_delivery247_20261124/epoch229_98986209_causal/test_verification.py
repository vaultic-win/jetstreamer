"""Metadata-only regressions; no service, census, or archive body is opened."""
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("causal_verify", Path(__file__).with_name("verify_private.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class Verification(unittest.TestCase):
    def setUp(self):
        self.release = dict(schema="foundation-epoch229-causal-verification-release-v1", publication_authorized=False,
            producer_release=dict(path=str(v.RUNTIME / "dispatch-release-9b0b3166da0dd317e94e8c737b31374617446604c9cced552497a08ce07af20a.json"),
                sha256="9b0b3166da0dd317e94e8c737b31374617446604c9cced552497a08ce07af20a"),
            registration=dict(path=str(v.RUNTIME / "cadence-registration.json"),
                sha256="a073b41edb74d6fa98a8503aefebb32c4ea61dd1dda499d67907bcd4a8d54400"))
        self.launch = dict(invocation_id="3270818e33c347209013e851720142f3", unit=v.PRODUCER)
        self.profile = dict(path=str(v.RUNTIME / "profile.json"), sha256=v.BIND)

    def check(self):
        def reference(path):
            return self.profile if Path(path).name == "profile.json" else dict(path=str(path), sha256="a" * 64)
        def bound(ref):
            if ref["path"].endswith("verification-release.json"):
                return copy.deepcopy(self.release)
            if ref["path"].endswith("cadence-registration.json"):
                return self.launch
            return {"causal229_98986209": {"profile": self.profile}}
        with patch.object(Path, "lstat", return_value=SimpleNamespace(st_mode=0o100400,st_uid=0,st_nlink=1)), \
             patch.object(Path, "resolve", lambda p: p), patch.object(v, "ref", reference), patch.object(v, "bound", bound):
            return v.verification_release()

    def test_fixed_producer_release_and_retry_are_bound(self):
        self.assertEqual(self.check(), self.release)
        for field in ("producer_release", "registration"):
            old = self.release[field]["sha256"]
            self.release[field]["sha256"] = "a" * 64
            with self.assertRaises(AssertionError): self.check()
            self.release[field]["sha256"] = old
        self.launch["invocation_id"] = "0cbdac0922de46889b5232f73285556e"
        with self.assertRaises(AssertionError): self.check()

    def test_publication_and_foreign_producer_rejected(self):
        self.release["publication_authorized"] = True
        with self.assertRaises(AssertionError): self.check()
        self.release["publication_authorized"] = False
        self.launch["unit"] = v.PRODUCER.replace("229", "230")
        with self.assertRaises(AssertionError): self.check()

    def test_integrity_operations_use_the_qualified_rust_collector(self):
        with patch.object(v, "semantic", return_value={}) as gate:
            v.valid_terminal("b" * 64)
            gate.assert_called_once_with("check-causal229-poh-terminal", "b" * 64)
        with patch.object(v, "semantic", return_value={}) as gate, patch.object(v, "file_sha", return_value="c" * 64):
            v.transcript(Path("/sealed/transcript"))
            gate.assert_called_once_with("check-causal229-poh-transcript", "/sealed/transcript", "c" * 64)
        self.assertEqual(str(v.ARCHIVE), "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98979572-disk-v1/output/epoch-229-slots-98978469-98986209.jet")


if __name__ == "__main__":
    unittest.main()
