"""Read-only metadata and failure-contract checks. Run as root to read the sealed evidence."""
import copy
import hashlib
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("retained230_fixture", HERE / "fixture.py")
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)


class NamespaceTests(unittest.TestCase):
    def setUp(self):
        self.plan = fixture.checked(HERE / "namespace-plan.json", fixture.PLAN_SHA)
        self.prospect = fixture.checked(HERE / "source-prospect.json", self.plan["source_prospect"]["sha256"])

    def verify(self):
        # Only the future deployed checkpoint-name reference is redirected to its tracked bytes.
        original = fixture.ref
        def staged(path):
            if Path(path) == fixture.KIT / "epoch-hashes.txt":
                return {"path": str(path), "sha256": original(HERE / "epoch-hashes.txt")["sha256"]}
            return original(path)
        with patch.object(fixture, "ref", staged):
            fixture.static_scope(self.plan, self.prospect)

    def test_actual_metadata_and_namespace_shape(self):
        self.verify()
        self.assertEqual(len(self.plan["bindings"]), 4)
        self.assertTrue(all(Path(row["destination"]).is_relative_to(fixture.FIXTURE) for row in self.plan["bindings"]))
        self.assertEqual(self.plan["argv"][1:4], ["230", str(fixture.FIXTURE / "ledger"), "--verify"])
        self.assertEqual(self.plan["argv"][6], "--qualification-end-slot=99681184")
        self.assertEqual((self.plan["worker_cpu"], self.plan["guard_cpu"]), (fixture.CPU, fixture.GUARD_CPU))
        self.assertEqual(len((HERE / "epoch-hashes.txt").read_text().splitlines()), 3)

    def test_real_bank_seam_and_write_versions(self):
        p = self.prospect
        m = json.loads(Path(p["predecessor"]["manifest"]["path"]).read_bytes())
        bank = fixture.bound(p["bootstrap_bank"])["result"]
        self.assertEqual(m["bootstrap"], bank["checkpoint"])
        self.assertEqual(m["terminal"], p["required_warm_seam"])
        self.assertEqual(m["bootstrap"], p["cold_bootstrap"])
        self.assertEqual(bank["reference"], p["prior_warm_reference"])
        self.assertEqual(bank["checkpoint"]["next_write_version"] - bank["reference"]["next_write_version"], 3379491)
        self.assertEqual(m["emitted_raw_write_versions"], {"start": 117325814527, "end": 117351168029})
        self.assertEqual(set(bank["comparison"]["differing_consensus_fields"]), set())
        self.assertIsNone(m["bootstrap_archive_sha256"])

    def test_stale_bindings_fail(self):
        base = self.plan["bindings"][0]
        for field in ["device", "inode", "ctime_ns", "mtime_ns", "size", "uid", "mode", "gid"]:
            with self.subTest(field=field):
                row = dict(base)
                row[field] += 1
                with self.assertRaises(AssertionError):
                    fixture.same_identity(row)

    def test_closed_archive_and_source_receipt_drift_fail(self):
        a = self.prospect["predecessor"]["archive"]["identity"]
        a["inode"] += 1
        with self.assertRaises(AssertionError): self.verify()
        a["inode"] -= 1
        self.plan["static_evidence"][0]["sha256"] = "0" * 64
        with self.assertRaises(AssertionError): self.verify()

    def test_checkpoint_alias_uses_only_sealed_names(self):
        for change in ("argv", "original", "destination", "extra"):
            plan = copy.deepcopy(self.plan)
            if change == "argv":
                plan["argv"][5] = "--epoch-hashes=" + self.prospect["checkpoint_names"]["path"]
            elif change == "extra":
                plan["metadata_aliases"] *= 2
            else:
                plan["metadata_aliases"][0][change] = "foreign"
            with self.subTest(change=change), self.assertRaises(AssertionError):
                fixture.metadata_aliases(plan)

    def test_actual_prior_kernel_trace_and_rejection(self):
        old = fixture.BASE / "horizon230-99673304-stock-workerless-dec10-v1"
        previous = json.loads((old / "stdout").read_bytes())
        trace = (old / "consumed-fixture-root/receipts/exec.trace").read_text()
        root = Path(previous["denied_bound_executable"]).parents[2]
        self.assertEqual(hashlib.sha256(trace.encode()).hexdigest(), previous["exec_trace_sha256"])
        self.assertEqual(fixture.denied_worker_exec(previous["node_log"], trace, root), previous["denied_bound_executable"])
        for bad in (trace.replace('EACCES', 'ENOENT'), trace + trace):
            with self.assertRaises((AssertionError, ValueError)):
                fixture.denied_worker_exec(previous["node_log"], bad, root)


if __name__ == "__main__":
    unittest.main()
