from pathlib import Path
from hashlib import sha256
import json
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prepare_source as p
from prefix import assess


class SourceTests(unittest.TestCase):
    def test_compact_missing_order_and_false_positives(self):
        rows=[[p.PREV,1,3,"x"],[p.PREV+1,4,3,"y"],[p.PREV+2,6,3,"z"]]
        self.assertEqual(p.reconcile(rows,[p.PREV+1]),[p.PREV+2])
        with self.assertRaises(AssertionError): p.reconcile(rows,[p.PREV+1,p.PREV+2])
        with self.assertRaises(AssertionError): p.reconcile(rows,[p.PREV+5])
        with self.assertRaises(AssertionError): p.reconcile(rows,[p.PREV+1,p.PREV+1])

    def test_independent_finalized_bitmap_and_boundary(self):
        doc=json.loads((HERE/"source-prospect.json").read_bytes())
        self.assertEqual(sha256((HERE/"source-prospect.json").read_bytes()).hexdigest(),"ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34")
        last,headers=p.capture(Path(doc["finalized_capture"]["path"]))
        old=p.obj(doc["source"])
        slots=p.obj(old["current_source"])["finalized_slots"]+p.obj(old["source_blocks"])["finalized_slots"]+last
        bits=(HERE/"finalized.bits").read_bytes()
        decoded=[s for s in range(p.FIRST,p.LAST+1) if bits[(s-p.FIRST)//8] & (1<<((s-p.FIRST)%8))]
        self.assertEqual(decoded,slots)
        self.assertEqual(len(last),6000)
        self.assertEqual(len(decoded),37000)
        self.assertEqual(headers,doc["headers"])
        self.assertEqual(doc["all_exclusions"],p.EXCLUDED)
        self.assertEqual(doc["compact_only_new"],[])

    def test_native_closure_is_late_bound(self):
        doc=json.loads((HERE/"source-prospect.json").read_bytes())
        self.assertIsNone(doc["actual_91671049_checkpoint"])
        self.assertIsNone(doc["old_full_poh_and_strict_drain"])
        with self.assertRaises((ValueError,KeyError)): assess({"schema":"foreign"},{},{},{})
        self.assertFalse(doc["successor_native_ready"])
        self.assertFalse(doc["admitted"])

    def test_genuine_recheck(self):
        with tempfile.TemporaryDirectory() as f:
            out=Path(f)
            doc=json.loads((HERE/"source-prospect.json").read_bytes())
            ref=p.prepare(out,Path(doc["finalized_capture"]["path"]))
            proof=p.obj(ref)
            for key in ("source_rows","checkpoint_names"):
                self.assertEqual(proof[key]["sha256"],doc[key]["sha256"])
                proof[key]["path"]=doc[key]["path"]
            self.assertEqual(proof,doc)


if __name__=="__main__":
    unittest.main()
