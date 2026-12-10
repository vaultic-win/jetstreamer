"""Validate the real held seam and reject false Bank comparison evidence."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

P = Path(__file__).with_name("prepare.py")
spec = importlib.util.spec_from_file_location("bank266_next", P)
bank = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bank)


class NextBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope = bank.scope()
        cls.prior = json.loads(Path(cls.scope["protected_inputs"]["prior_bank"]["path"]).read_bytes())["result"]

    def result(self):
        ref = deepcopy(self.scope["reference"])
        cold = dict(ref, write_count=0, next_write_version=ref["next_write_version"] + 100)
        return dict(schema="foundation-historical-bootstrap-bank-probe-v1", invocation_id="a" * 32,
                    publication_authorized=False, replay_entries_processed=0,
                    worker_handshake=deepcopy(self.prior["worker_handshake"]),
                    reference=ref, checkpoint=cold, comparison=dict(consensus_match=True,
                    differing_consensus_fields=[], write_version_cursor_match=False))

    def test_exact_held_seam_and_actor(self):
        self.assertEqual(self.scope["reference"]["slot"], 115127248)
        self.assertEqual(self.scope["bindings"][0]["size"], 16442948464)
        self.assertFalse(self.scope["publication_authorized"])
        self.assertFalse(self.scope["replay_authorized"])
        self.assertEqual(hashlib.sha256(bank.actor_image()).hexdigest(), bank.ACTOR_SHA)
        image=bank.actor_image().decode()
        self.assertIn('held_fit = runpy.run_path(str(helper))["full"]',image)
        self.assertIn("horizon-qualify-266-115133733-frozen-bank-dec10-v1.service",image)

    def test_separate_cold_cursor(self):
        result = bank.compare(self.result(), self.scope, self.prior, "a" * 32)
        self.assertEqual(result["cold_minus_warm"], 100)
        self.assertFalse(result["verified_normalized_history"])

    def test_consensus_drift_is_rejected(self):
        for key in bank.CONSENSUS:
            with self.subTest(field=key):
                result=self.result();v=result["checkpoint"][key]
                result["checkpoint"][key] = (not v if isinstance(v,bool) else v+1 if isinstance(v,int) else v+"x")
                with self.assertRaises(ValueError):
                    bank.compare(result,self.scope,self.prior,"a"*32)

    def test_wrong_identity_or_execution_is_rejected(self):
        changes=[("schema","foreign"),("invocation_id","b"*32),("publication_authorized",True),
                 ("replay_entries_processed",1),("replay_entries_processed",False),
                 ("worker_handshake",{}),("reference",{})]
        for key,value in changes:
            with self.subTest(field=key,value=value):
                result=self.result();result[key]=value
                with self.assertRaises((ValueError,KeyError)):
                    bank.compare(result,self.scope,self.prior,"a"*32)

    def test_false_cursor_verdict_is_rejected(self):
        result=self.result();result["comparison"]["write_version_cursor_match"]=True
        with self.assertRaises(ValueError):
            bank.compare(result,self.scope,self.prior,"a"*32)
        result=self.result();result["checkpoint"]["write_count"]=1
        with self.assertRaises(ValueError):
            bank.compare(result,self.scope,self.prior,"a"*32)

    def test_wrong_source_binding_is_rejected(self):
        with patch.object(bank,"OLD_SHA","0"*64):
            with self.assertRaises(ValueError):bank.actor_image()
        refs=deepcopy(bank.SHAS);p,_=refs["intake"];refs["intake"]=(p,"0"*64)
        with patch.object(bank,"SHAS",refs):
            with self.assertRaises(ValueError):bank.scope()


if __name__ == "__main__":
    unittest.main()
