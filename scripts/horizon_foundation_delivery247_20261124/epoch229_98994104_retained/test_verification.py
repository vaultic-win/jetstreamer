"""Metadata-only regressions; no service, census, or archive body is opened."""
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
import runpy
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("causal_verify", Path(__file__).with_name("verify_private.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class Verification(unittest.TestCase):
    def setUp(self):
        self.release = dict(schema="foundation-epoch229-retained-98994104-verification-release-v1", publication_authorized=False,
            producer_release=dict(path=str(v.RUNTIME / "dispatch-release-9b0b3166da0dd317e94e8c737b31374617446604c9cced552497a08ce07af20a.json"),
                sha256="9b0b3166da0dd317e94e8c737b31374617446604c9cced552497a08ce07af20a"),
            registration=dict(path=str(v.RUNTIME / "cadence-registration.json"),
                sha256="a073b41edb74d6fa98a8503aefebb32c4ea61dd1dda499d67907bcd4a8d54400"))
        self.release["producer_invocation"]="3270818e33c347209013e851720142f3"
        self.launch = dict(invocation_id="3270818e33c347209013e851720142f3", unit=v.PRODUCER)
        self.profile = dict(path=str(v.RUNTIME / "profile.json"), sha256=v.BIND)
        self.launch["profile"]=self.profile
        self.expected_registration=copy.deepcopy(self.release["registration"])

    def check(self):
        def reference(path):
            return self.profile if Path(path).name == "profile.json" else self.expected_registration if Path(path).name == "cadence-registration.json" else dict(path=str(path), sha256="a" * 64)
        def bound(ref):
            if ref["path"].endswith("verification-release.json"):
                return copy.deepcopy(self.release)
            if ref["path"].endswith("cadence-registration.json"):
                return self.launch
            return {"retained229_98994104": {"profile": self.profile}}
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
            gate.assert_called_once_with("check-retained229-poh-terminal", "b" * 64)
        with patch.object(v, "semantic", return_value={}) as gate, patch.object(v, "file_sha", return_value="c" * 64):
            v.transcript(Path("/sealed/transcript"))
            gate.assert_called_once_with("check-retained229-poh-transcript", "/sealed/transcript", "c" * 64)
        self.assertEqual(str(v.ARCHIVE), "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1/output/epoch-229-slots-98978469-98994104.jet")

    def test_sequential_admin_core_requires_exact_watcher(self):
        mod=runpy.run_path(str(Path(__file__).with_name('install_verification.py')))
        unit=mod['WATCHER']
        owner=dict(InvocationID='f52219c9017f40fc8e8f5ce0586ab23d',MainPID='727834',AllowedCPUs='25',
            MemoryMax=str(2<<30),MemorySwapMax='0',ActiveState='active',ControlGroup='/system.slice/'+unit)
        watcher=dict(unit=unit,watcher={k:value for k,value in owner.items() if k!='ControlGroup'})
        self.assertEqual(mod['sequential_owner']({unit:owner},{},watcher),owner)
        for key in ('InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ActiveState','ControlGroup'):
            wrong=dict(owner);wrong[key]='wrong'
            with self.assertRaises((AssertionError,ValueError)):mod['sequential_owner']({unit:wrong},{},watcher)
        for cpu in ('25','89','24-25','88-89'):
            with self.assertRaises(AssertionError):mod['sequential_owner']({unit:owner,'foreign':dict(AllowedCPUs=cpu)},{},watcher)
            with self.assertRaises(AssertionError):mod['sequential_owner']({unit:owner},{'guard':dict(AllowedCPUs=cpu)},watcher)

    def test_units_wait_for_successful_terminal_drain(self):
        mod=runpy.run_path(str(Path(__file__).with_name('prepare_verification.py')))
        rendered=mod['render']('a'*64)
        self.assertIn('After='+mod['WATCHER'],rendered[mod['DISPATCH']])
        self.assertEqual(rendered['terminal-onsuccess.conf'],'[Unit]\nOnSuccess='+mod['DISPATCH']+'\n')
        for unit in (mod['DISPATCH'],mod['COLLECT']):
            for expected in ('AllowedCPUs=25','CPUAffinity=25','MemoryMax=1G','MemorySwapMax=0','Restart=no'):
                self.assertIn(expected,rendered[unit])
        with self.assertRaises(AssertionError):mod['render']('a'*63)


if __name__ == "__main__":
    unittest.main()
