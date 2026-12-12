"""Use the completed metadata capture and the accepted controls. No RPC or index access."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prepare_source as p
import prefix as prior

SOURCE="b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10"


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=p.bound(HERE/"source-prospect.json",SOURCE)
        cls.proof=p.obj(cls.data["actual_prefix"])

    def test_authentication(self):
        receipt=p.obj(self.data["authenticated_snapshot"])
        self.assertTrue(receipt["authenticated"])
        self.assertEqual(receipt["payload_bytes_read"],0)
        row=p.obj(receipt["metadata"])
        self.assertEqual(p.exact_snapshot(row),self.data["target"])
        for key in ("bucket","name","generation","size","md5_hash","crc32c_hash","etag","storage_url"):
            with self.subTest(key=key),self.assertRaises(AssertionError):
                p.exact_snapshot(row|{key:"other"})

    def test_all_finalized_pages_and_bitmap(self):
        old=p.prior_blocks(p.obj(self.data["source"]))
        new,edges=p.capture(p.CAPTURE/"retrieval.json")
        self.assertEqual(edges,self.data["headers"])
        self.assertEqual([len(old),len(new),len(old+new)],[37000,6300,43300])
        data=p.pack(old+new)
        self.assertEqual(data,(HERE/"finalized.bits").read_bytes())
        self.assertEqual(sha256(data).hexdigest(),self.data["finalized_bitmap"]["sha256"])
        self.assertEqual(len(data),6202)
        self.assertFalse(set(old+new).intersection(p.EXCLUDED))

    def test_compact_metadata(self):
        rows=p.obj(self.data["source_rows"])
        slots=p.obj(self.data["finalized_capture"])["finalized_slots"]
        self.assertEqual(p.reconcile(rows,slots),[])
        self.assertEqual(self.data["all_exclusions"],p.EXCLUDED)
        self.assertEqual(self.data["suspicious_order_pairs"],[])
        self.assertEqual((len(rows),rows[0][0],rows[-1][0]),(6301,p.PREV,p.LAST))
        self.assertEqual(rows[-1][1]+rows[-1][2]-rows[0][1]-rows[0][2],4088594195)
        for wrong in (rows[:1]+rows[2:],rows+[rows[2]],rows[:1]+[rows[1][:1]+[0]+rows[1][2:]]+rows[2:]):
            with self.assertRaises(AssertionError):
                p.reconcile(wrong,slots)

    def test_predecessor_actual(self):
        self.assertEqual(prior.collect(prior.DRAIN),self.proof)
        self.assertEqual(self.data["obligations"],self.proof["checkpoint_obligations"])
        self.assertEqual(len(self.data["obligations"]),7)
        self.assertEqual(self.data["original_warm_cursor"],92000597123)
        self.assertEqual(self.proof["prefix_raw_range"],{"start":92024232604,"end":92118811955})
        with self.assertRaises(ValueError):
            prior.collect(prior.STRICT)

    def test_predecessor_drift(self):
        receipts=[p.obj(self.proof[k]) for k in ("full","strict","verified_drain","completion")]
        prior.assess(*receipts)
        for index,key,value in (
            (0,"positions",35508),(0,"full_poh_verified",False),(0,"producer_invocation","0"*32),
            (1,"raw_write_end_exclusive",92118811955),(1,"positions",42394),(1,"strict_overlap_accepted",False),
            (2,"guarded_producer_closed",False),(2,"pid1_success_cursor",None),(2,"verifier_invocation",None),
            (3,"strict_overlap_verified",False),(3,"terminal",self.proof["launch"]),
            (3,"full_poh",self.proof["strict"]),(3,"publication_authorized",True)):
            changed=deepcopy(receipts)
            changed[index][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                prior.assess(*changed)

    def test_plan(self):
        plan=json.loads((HERE/"qualification-plan.json").read_bytes())
        old=json.loads((HERE.parent/"epoch212_91677935_source/qualification-plan.json").read_bytes())
        self.assertEqual(plan["cargo_argv"],old["cargo_argv"])
        self.assertEqual(plan["harness_argv"][:19],old["harness_argv"])
        self.assertEqual(len(plan["harness_argv"]),22)
        self.assertEqual(sum('--ignored' in row for row in plan["harness_argv"]),6)
        self.assertEqual(plan["source_sha256"],SOURCE)
        self.assertEqual(plan["actual_predecessor_manifest"],self.proof["manifest"])
        self.assertEqual(plan["actual_predecessor_cursor"],92118811955)
        self.assertFalse(plan["admitted"] or plan["controls_qualified"])
        self.assertEqual(plan["checkpoint_names_sha256"],sha256((HERE/"epoch-hashes.txt").read_bytes()).hexdigest())
        self.assertEqual((HERE/"epoch-hashes.txt").read_text().splitlines()[-1],self.data["target"]["name"].split("/")[-1])


if __name__=="__main__":
    unittest.main()
