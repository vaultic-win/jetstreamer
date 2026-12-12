"""Pure source tests. Set --approved to read only pinned small closed records."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CAPTURE = runpy.run_path(str(HERE / "capture_headers.py"))
RUST = HERE.parents[2] / "tools/horizon257-source-profile/src/bin/epoch229_99001853_retained_source.rs"
PROSPECT = HERE / "source-prospect.json"
BINDING = HERE / "closure-binding.json"
approved = "--approved" in sys.argv
if approved:
    sys.argv.remove("--approved")


def bound(r):
    p = Path(r["path"])
    assert p.resolve(strict=True) == p and p.stat().st_size <= 4 << 20
    raw = p.read_bytes()
    assert sha256(raw).hexdigest() == r["sha256"]
    return json.loads(raw)


def synthetic(req):
    def h(n):
        return "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW" if n == 98994104 else str(n)
    n = req["params"][0]
    if req["method"] == "getBlocks":
        result = list(range(n, req["params"][1] + 1))
    else:
        result = dict(blockhash=h(n), previousBlockhash=h(n-1), parentSlot=n-1,
                      blockHeight=88646800+n-98994104)
    return json.dumps(dict(jsonrpc="2.0", id=req["id"], result=result)).encode()


class Source(unittest.TestCase):
    def test_local_pins(self):
        src = RUST.read_text()
        self.assertIn(sha256(PROSPECT.read_bytes()).hexdigest(), src)
        p = json.loads(PROSPECT.read_bytes())
        b = bound(p["closure_binding"])
        self.assertIn(p["closure_binding"]["sha256"], src)
        self.assertEqual(len(b["refs"]), 16)
        self.assertEqual([p[k] for k in ("first","recorded_first","last")], [98978469,98994105,99001853])
        for k in ("positions","blocks","skips"):
            self.assertEqual(p[k], p["overlap"][k] + p["new_segment"][k])
        self.assertEqual(p["overlap"]["raw_write_end_exclusive"], 114874997569)
        self.assertFalse(p["overlap"]["history_exception_allowed"])
        self.assertEqual(p["required_signed_repair_count"],21)
        self.assertTrue(all(str(i) in src for i in p["causal_repairs_preserved"]))

    def test_capture_resumes_without_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = CAPTURE["capture"](tmp, synthetic)
            self.assertEqual(len(list(Path(tmp).glob("*.json"))), 71)
            self.assertEqual(a, CAPTURE["capture"](tmp, None))
            self.assertEqual(a["blocks"],7749)

    def test_bad_pages_and_headers(self):
        for bad in ("height","link","duplicate","missing","payload","id"):
            def altered(req):
                x = json.loads(synthetic(req))
                r = x["result"]
                if req["method"] == "getBlocks":
                    if bad == "duplicate":r.append(r[-1])
                    if bad == "missing" and r[-1] == 99001853:r.pop()
                    if bad == "id":x["id"]="foreign"
                else:
                    if bad == "height":r["blockHeight"]+=1
                    if bad == "link":r["previousBlockhash"]="foreign"
                    if bad == "payload":r["transactions"]=[]
                return json.dumps(x).encode()
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):CAPTURE["capture"](tmp, altered)
                self.assertFalse((Path(tmp)/"finalized-census.json").exists())


@unittest.skipUnless(approved,"requires approved private receipt metadata")
class Closed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = json.loads(PROSPECT.read_bytes())
        cls.refs = bound(cls.p["closure_binding"])["refs"]
        cls.d = {k:bound(r) for k,r in cls.refs.items()}

    def test_terminal_and_two_checks(self):
        r,d=self.refs,self.d
        t,c,v=d["terminal"],d["completion"],d["drain"]
        self.assertEqual(t["launch"],r["registration"])
        self.assertEqual(t["producer"]["Result"],"success")
        g=t["guard"]
        self.assertEqual((g["InvocationID"],g["ExecMainStatus"],g["Result"]),
                         ("81a804f0c5854ecbb4b735f7aaf5f8d0","1","exit-code"))
        self.assertGreater(int(g["ExecMainStartTimestampMonotonic"]),int(t["producer"]["ExecMainExitTimestampMonotonic"]))
        for row in (g,t["producer"]):
            self.assertEqual((row["MainPID"],row["ControlPID"],row["ControlGroup"],row["Job"]),("0","0","",""))
        self.assertEqual(t["private_output"]["terminal_checkpoint"]["next_write_version"],114874997569)
        self.assertEqual(c["producer_invocation"],t["invocation_id"])
        self.assertEqual((c["positions"],c["blocks"],c["skipped_slots"]),(15636,14500,1136))
        self.assertTrue(c["full_poh_verified"] and v["guarded_producer_closed"] and v["pid1_success_cursor"])
        self.assertEqual(v["completion"],r["completion"])
        self.assertEqual(v["launch"],r["launch"])
        b,o=d["accepted"],d["output"]
        self.assertEqual(b["result"],o)
        self.assertEqual(b["launch"],r["strict"])
        self.assertEqual(b["output"],r["output"])
        self.assertTrue(b["pid1_success_cursor"] and b["strict_overlap_verified"])
        self.assertEqual(o["plan"],r["plan"])
        self.assertEqual(o["successor_drain"],r["drain"])
        self.assertEqual(o["successor_full_poh"],r["completion"])
        self.assertEqual(o["successor_invocation"],t["invocation_id"])
        self.assertFalse(o["normalized_history_accepted"])
        self.assertEqual((o["positions"],o["blocks"],o["skips"]),(7741,7200,541))
        self.assertEqual(o["checkpoint"],d["source"]["overlap"]["checkpoint"])
        self.assertEqual(d["strict"]["owner"]["InvocationID"],"b04c4ec5093448b9a0eb6862a26a7250")

    def test_causal_chain(self):
        t=self.d["terminal"]
        e=t["private_output"]["causal_229_evidence"]
        seen=[]
        for i,key in enumerate(("", "later","third","fourth","fifth","sixth")):
            b=e[key+"_causal_discriminator"] if key else e
            site=self.p["causal_repairs_preserved"][i]
            self.assertEqual(b["worker_sha256"],self.d["profile"]["worker"]["sha256"])
            self.assertEqual(b["worker_pid"],e["worker_pid"])
            self.assertEqual(b["banks"][-1]["slot"],site)
            self.assertNotEqual(b["banks"][-1]["bank_hash"],b["stock_after_one_leaf_reinsertion"])
            if key:
                self.assertEqual(b["preserved_prior_causal_slots"],seen)
                w=b["signed_archive_witnesses"]
                self.assertEqual(w["archive_identity"],t["private_output"]["archive"]["identity"])
                for role,n,ordinals in (("token",site,[0,116,267,481,97,469]),("vote",site+1,[0,151,1,272,342,0])):
                    x=w[role]
                    self.assertEqual((x["slot"],x["block_transaction_index"],x["status"]),(n,ordinals[i],"success"))
                    self.assertEqual(len(x["wire_sha256"]),64)
            seen.extend(x["slot"] for x in b["banks"])

    def test_finalized_pages_and_fresh_terminal(self):
        g=bound(self.p["terminal_metadata"])
        self.assertTrue(g["metadata_only"] and g["matched"])
        self.assertEqual(g["expected"],g["observed"])
        self.assertEqual(g["observed"]["generation"],"1633247237292305")
        self.assertEqual(g["observed"]["size"],10239022235)
        self.assertIn(self.p["terminal_accounts_hash"],g["observed"]["name"])
        a=bound(self.p["new_census"])
        slots=[]
        self.assertEqual(len(a["ranges"]),31)
        for n,b in enumerate(a["ranges"]):
            lo=98994105+256*n
            hi=min(lo+255,99001853)
            req=bound(b["request_ref"])
            self.assertEqual(req,b["request"])
            self.assertEqual(req["params"],[lo,hi,dict(commitment="finalized")])
            x=bound(b["response"])
            self.assertEqual(x["id"],req["id"])
            self.assertEqual(x["result"],sorted(set(x["result"])))
            self.assertTrue(all(lo<=s<=hi for s in x["result"]))
            slots.extend(x["result"])
        self.assertEqual((len(slots),slots[0],slots[-2],slots[-1]),(7300,98994105,99001852,99001853))
        edges={}
        for key,e in a["edges"].items():
            req=bound(e["request_ref"])
            self.assertEqual(req,e["request"])
            self.assertEqual(req["params"],[e["slot"],CAPTURE["HEADER"]])
            x=bound(e["response"])
            self.assertEqual(x["id"],req["id"])
            edges[key]=x["result"]
        self.assertEqual(edges["seam"],self.d["source"]["finalized_edges"]["last"])
        self.assertEqual(edges["first"]["previousBlockhash"],edges["seam"]["blockhash"])
        self.assertEqual(edges["last"]["previousBlockhash"],edges["parent"]["blockhash"])
        self.assertEqual(edges["last"]["blockhash"],self.p["terminal_blockhash"])
        self.assertEqual(edges["last"]["blockHeight"]-edges["seam"]["blockHeight"],len(slots))


if __name__=="__main__":
    if not __debug__:raise SystemExit("debug checks required")
    unittest.main()
