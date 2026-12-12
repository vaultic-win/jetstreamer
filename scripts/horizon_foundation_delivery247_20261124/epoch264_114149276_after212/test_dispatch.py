"""Offline contract tests; never imports a live helper or starts a service."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

ROOT=Path(__file__).resolve().parents[3]
D=runpy.run_path(str(Path(__file__).with_name("dispatch.py")))
P=ROOT/"scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/aliases.json"

class Mapping(unittest.TestCase):
    def setUp(self):
        self.old=json.loads(P.read_text())["paths"]
        self.before={name:"d"*64 if name==D["REGISTRY"] else row["compiled_sha256"] for name,row in self.old.items()}
        self.before[D["ORIGINAL"]]=D["OLD"]["verify-private.py"]
        self.paths={}
        for name,prior in self.old.items():
            donor=D["N"]+"verification_handoff_retained230_after212_v1.rs" if name==D["REGISTRY"] else prior["compiled_copy"]
            retained={prior["donor_copy"]:prior["donor_sha256"],prior["compiled_copy"]:prior["compiled_sha256"]}
            retained[donor]=self.before[name]
            self.paths[name]=dict(compiled_copy=D["ALIAS"] if name==D["REGISTRY"] else name[:-3]+"_retained266_115167580.rs",
                compiled_sha256="e"*64,original_sha256=prior["original_sha256"],donor_copy=donor,
                donor_sha256=self.before[name],retained=retained)
        self.descriptor={"paths":self.paths}
        self.rows=self.before|{name:row["compiled_sha256"] for name,row in self.paths.items()}|{D["SOURCE"]:"f"*64}
    def run_map(self):return D["mapped_rows"](self.rows,self.before,self.descriptor,self.old)
    def test_accepts_all_old_inputs_and_preserves_historic_aliases(self):
        rows,retained=self.run_map()
        self.assertEqual(rows[D["ALIAS"]],"e"*64)
        self.assertEqual(rows[D["REGISTRY"]],self.old[D["REGISTRY"]]["original_sha256"])
        self.assertEqual(len(retained),16)
    def test_no_missing_donor_input(self):
        del self.rows[D["ORIGINAL"]]
        with self.assertRaises(AssertionError):self.run_map()
    def test_no_unmapped_changed_input(self):
        self.rows[D["ORIGINAL"]]="1"*64
        with self.assertRaises(AssertionError):self.run_map()
    def test_no_foreign_extra_source(self):
        self.rows["foreign.rs"]="1"*64
        with self.assertRaises(AssertionError):self.run_map()
    def test_actor_is_required(self):
        del self.rows[D["SOURCE"]]
        with self.assertRaises(AssertionError):self.run_map()
    def test_mapping_rejection_matrix(self):
        for key,value in [("compiled_copy","foreign.rs"),("original_sha256","1"*64),("donor_copy","foreign.rs"),("donor_sha256","1"*64),("compiled_sha256","1"*64),("retained",{})]:
            with self.subTest(key=key):
                saved=copy.deepcopy(self.paths[D["REGISTRY"]]);self.paths[D["REGISTRY"]][key]=value
                with self.assertRaises(AssertionError):self.run_map()
                self.paths[D["REGISTRY"]]=saved
    def test_exact_path_set(self):
        self.paths["foreign.rs"]=self.paths[D["REGISTRY"]]
        with self.assertRaises(AssertionError):self.run_map()
    def test_no_loss_of_test_results(self):
        before={"additional_exact_tests":{"good":"test good ... ok\n1 passed; 0 failed; 0 ignored","bad":"test bad ... ok\n0 passed; 0 failed; 1 ignored"}}
        self.assertEqual(D["successful_tests"](before),{"good"})

class Scope(unittest.TestCase):
    def setUp(self):
        self.old={"guarded_replay_profile":D["ref"](D["RUNTIME"]/"profile.json",D["PROFILE"]),"reader":{"path":"/reader","sha256":"a"*64}}
        self.scope=dict(schema="foundation-epoch264-114149276-after212-dispatch-v1",publication_authorized=False,admission_issued=False,
            handback_unit=D["DISPATCH"],collection_unit=D["COLLECTION"],verifier_unit=D["UNIT"],verifier_cpus=[28,29],
            producer="horizon-qualify-264-114149276-retained-disk-v3.service",guarded_replay_profile=self.old["guarded_replay_profile"],
            worker_scope=D["ref"](D["STATE"]/"dispatch-scope.json",D["OLD"]["dispatch-scope.json"]),
            prior_installation=D["ref"](D["STATE"]/"installation.json",D["OLD"]["installation.json"]),reader=self.old["reader"],actor={"path":str(D["NEW"]/"verify-private.py")})
    def test_exact_scope(self):D["validate_scope"](self.scope,self.old)
    def test_foreign_scope_rejection(self):
        for key,value in [("publication_authorized",True),("admission_issued",True),("verifier_cpus",[38,39]),("producer","foreign"),("reader",{}),("worker_scope",{}),("prior_installation",{}),("actor",{"path":"/foreign"}),("handback_unit","foreign"),("collection_unit","foreign"),("guarded_replay_profile",{})]:
            with self.subTest(key=key):
                mutated=copy.deepcopy(self.scope);mutated[key]=value
                with self.assertRaises(AssertionError):D["validate_scope"](mutated,self.old)

if __name__=="__main__":unittest.main()
