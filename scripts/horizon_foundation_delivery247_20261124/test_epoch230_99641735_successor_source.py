"""Fixtures for the metadata-only epoch 230 handoff."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import epoch230_99641735_successor_source as actor


FIELDS = {
    "bucket": "bucket", "name": "name", "generation": "generation", "etag": "etag",
    "crc32c_hash": "crc32c", "md5_hash": "md5Hash", "storage_url": "uri",
}


class MetadataHandoff(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / "prepared.json"
        self.lineage = {"source": actor.PROSPECT, "terminal": actor.TERMINAL, "verified_drain": actor.POH,
                        "strict_overlap_drain": actor.OVERLAP}
        self.fixed = {ref["path"]: ref for ref in self.lineage.values()}
        self.calls = []

        def ref(path):
            name = str(path)
            return self.fixed.get(name) or {
                "path": name, "sha256": hashlib.sha256(Path(name).read_bytes()).hexdigest(),
            }

        def bound(reference):
            if reference["path"] == "/test/access.json":
                assert reference["sha256"] == actor.ACCESS_SHA256
                return {"account": "fixture", "billing_project": "fixture"}
            assert reference == ref(reference["path"])
            return json.loads(self.output.read_bytes())

        def describe(endpoint, access):
            assert access["billing_project"] == "fixture"
            self.calls.append(endpoint["uri"])
            return actor.expected_metadata(endpoint, FIELDS)

        def seal(path, row):
            with path.open("x") as stream:
                json.dump(row, stream, sort_keys=True)

        self.ops = {"ref": ref, "bound": bound}
        self.module = {"ACCESS": Path("/test/access.json"), "METADATA_FIELDS": FIELDS,
                       "describe": describe, "seal": seal}

    def publish(self):
        return actor.publish_metadata(self.ops, self.module, self.lineage, path=self.output)

    def test_both_pinned_reads_produce_one_idempotent_metadata_receipt(self):
        receipt = self.publish()
        data = self.ops["bound"](receipt)
        self.assertEqual(data["input_metadata"]["bootstrap"]["generation"], "1633495973678151")
        self.assertEqual(data["input_metadata"]["terminal"]["generation"], "1633495973816648")
        self.assertEqual(data["payload_bytes_read"], 0)
        self.assertFalse(data["intake_admitted"])
        self.assertFalse(data["publication_authorized"])
        self.assertEqual(self.publish(), receipt)
        self.assertEqual(self.calls, [row["uri"] for row in actor.INPUTS.values()])

    def test_no_receipt_when_second_pinned_read_fails(self):
        describe = self.module["describe"]
        def fail_terminal(endpoint, access):
            if endpoint["slot"] == actor.LAST:
                raise RuntimeError("reauthentication needed")
            return describe(endpoint, access)
        self.module["describe"] = fail_terminal
        with self.assertRaisesRegex(RuntimeError, "reauthentication"):
            self.publish()
        self.assertFalse(self.output.exists())

    def test_wrong_generation_checksum_or_drain_cannot_seal(self):
        describe = self.module["describe"]
        for correction in ({"generation": "1633495973816649"}, {"crc32c_hash": "xxxxxx=="}):
            with self.subTest(correction=correction):
                self.module["describe"] = lambda endpoint, access: (
                    describe(endpoint, access) | (correction if endpoint["slot"] == actor.LAST else {}))
                with self.assertRaises(AssertionError):
                    self.publish()
                self.assertFalse(self.output.exists())
        self.module["describe"] = describe
        self.fixed[actor.OVERLAP["path"]] = actor.OVERLAP | {"sha256": "0" * 64}
        with self.assertRaises(AssertionError):
            self.publish()
        self.assertFalse(self.output.exists())


class FinalizedCensus(unittest.TestCase):
    def setUp(self):
        self.data = {}

        def evidence(name, method, params, result):
            self.data[f"{name}-request"] = {"method": method, "params": params, "id": name}
            self.data[f"{name}-response"] = {"result": result, "id": name}
            return {"request": f"{name}-request", "response": f"{name}-response"}

        windows = []
        for first in range(actor.FIRST, actor.LAST + 1, 500):
            last = min(first + 499, actor.LAST)
            slots = [slot for slot in range(first, last + 1) if not actor.FIRST < slot <= actor.FIRST + 419]
            windows.append(evidence(str(first), "getBlocks", [first, last, {"commitment": "finalized"}], slots)
                           | {"first": first, "last": last, "finalized_blocks": len(slots)})
        boot = {"blockhash": actor.BOOTSTRAP_BLOCKHASH, "blockHeight": 10}
        end = {"blockhash": actor.TERMINAL_BLOCKHASH, "blockHeight": 7_410}
        child = {"blockHeight": 11, "parentSlot": actor.BOOTSTRAP, "previousBlockhash": actor.BOOTSTRAP_BLOCKHASH}
        self.source = {"finalized_census": windows, "bootstrap_rpc": boot, "terminal_rpc": end,
                       "first_finalized_child": {"slot": actor.FIRST, **child},
                       "rpc_basis": [evidence(name, "getBlock", [slot, {"commitment": "finalized"}], body)
                                     for name, slot, body in (("boot", actor.BOOTSTRAP, boot),
                                                              ("end", actor.LAST, end), ("child", actor.FIRST, child))]}

    def test_exact_census_and_first_child(self):
        actor.verify_census(self.source, self.data.__getitem__)

    def test_foreign_or_missing_evidence_fails(self):
        self.data["child-response"]["result"]["previousBlockhash"] = "wrong"
        with self.assertRaises(AssertionError):
            actor.verify_census(self.source, self.data.__getitem__)
        self.source["finalized_census"].pop(0)
        with self.assertRaises(AssertionError):
            actor.verify_census(self.source, self.data.__getitem__)


if __name__ == "__main__":
    unittest.main()
