"""All checks are offline. No emitted actor is loaded, compiled or executed."""
import ast
import copy
import json
import runpy
import unittest
from pathlib import Path

p=runpy.run_path(str(Path(__file__).with_name("prepare.py")))
R=p["R"]
class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v,cls.summary=p["generated"](False)
        cls.rows=json.loads(cls.v["prepared-kits.json"])
        cls.joint=json.loads(cls.v["joint-review.json"])

    def test_metadata_closure(self):
        self.assertEqual(len(self.v),20)
        self.assertEqual(self.summary["aggregate_sha256"],R["sha"](R["encode"]({k:R["sha"](v) for k,v in self.v.items()})))
        self.assertFalse(self.summary["publication_authorized"])
        self.assertFalse(self.summary["compiler_started"])
        self.assertEqual(self.joint["predecessor_inputs"],726)
        self.assertEqual(self.joint["active_inputs"],727)
        self.assertEqual(len(self.joint["aliases"]),5)
        self.assertEqual(set(self.rows),{"helper","native","fleet"})
        for k,b in self.v.items():
            if k.endswith(".py"):ast.parse(b,filename=k)
            else:json.loads(b)

    def test_plan_and_envelope(self):
        for role,row in self.rows.items():
            item=role+"/deployment-plan.json"
            self.assertEqual(row["plan"],R["ref"](R["BASE"]/item,R["sha"](self.v[item])))
            plan=json.loads(self.v[item])
            self.assertEqual(plan["destination"],row["kit"])
            self.assertEqual(len(plan["members"]),4)
            for m in plan["members"]:
                key=role+"/"+m["name"]
                self.assertEqual(m["sha256"],R["sha"](self.v[key]))
                self.assertEqual(Path(m["source"]),R["BASE"]/key)
                self.assertEqual(m["mode"],0o444)
            self.assertEqual(row["physical_cpus"],list(range(48,52)))
            self.assertEqual(row["excluded_siblings"],list(range(112,116)))
            self.assertEqual(row["memory_bytes"],6<<30)
            self.assertEqual(row["persistent_bytes"],(512 if role=="helper" else 128)<<20)
            self.assertEqual(row["maximum_seconds"],240 if role=="fleet" else 180)
            self.assertEqual(row["admission_release"],R["ref"](R["RELEASE"],R["RELEASE_SHA"]))
            s=self.v[role+"/admit.py"].decode()
            for needle in (row["unit"],Path(row["kit"]).name,R["RELEASE_SHA"],"MemorySwapMax=0",
                    "CPUAffinity=48-51","AllowedCPUs=48-51","PrivateNetwork=yes","CPUS={48,49,50,51}"):
                self.assertIn(needle,s)
            self.assertNotIn("20-23",s)
            for name in ("admit.py","build.py"):
                actor=self.v[role+"/"+name].decode()
                self.assertNotIn(str(R["OLD_TREE"]),actor)
                self.assertNotIn("{20,21,22,23}",actor)
                self.assertIn(row["unit"],actor)
            self.assertEqual(R["sha"](self.v[role+"/account_controller.py"]),R["PROJECT"])

    def test_exact_commands_and_hashes(self):
        for k in ("native","fleet"):
            old=R["pinned"](R["OLD"]/k/"sources.json",p["DIGESTS"][k][2])
            spec=json.loads(self.v[k+"/sources.json"])
            self.assertEqual(len(spec["commands"]),3)
            self.assertEqual(len(spec["dependency_hashes"]),34)
            self.assertEqual(spec["dependency_hashes"],old["dependency_hashes"])
            self.assertEqual(spec["commands"],[[a.replace(str(R["OLD_TREE"]),str(R["TREE"])) for a in v] for v in old["commands"]])
            self.assertEqual(spec["source_revision"],R["BUILD"])
            d=R["donor"](k)[0]
            self.assertEqual(self.rows[k]["donor_acceptance"],self.joint["history"]["donors"][k]["acceptance"])
            expected=R["translated"](d["source_hashes"])
            self.assertEqual(len(expected),324 if k=="native" else 697)
            self.assertTrue(expected.items()<=spec["sources"].items())

    def test_deps_reject_revision_input_and_leaf_drift(self):
        for k in ("native","fleet"):
            d=R["donor"](k)[0]
            src=R["translated"](d["source_hashes"])
            leaves={a:R["translated"](b) for a,b in d["per_depfile_source_hashes"].items()}
            self.assertEqual(sorted(map(len,leaves.values())),[1,292,323] if k=="native" else [292,354,410])
            good=dict(source_revision=R["BUILD"],source_hashes=src,per_depfile_source_hashes=leaves)
            R["compare_compiled"](k,d,good,R["BUILD"])
            for mutation in ("revision","extra","file","missing","hash","leaf"):
                candidate=copy.deepcopy(good)
                if mutation=="revision":candidate["source_revision"]=R["RESTORED"]
                if mutation=="extra":candidate["source_hashes"]["new"]="0"*64
                if mutation=="file":candidate["per_depfile_source_hashes"]["new.d"]={}
                if mutation=="missing":candidate["source_hashes"].pop(R["ROUTE"])
                if mutation=="hash":candidate["source_hashes"][R["MOD"]]="0"*64
                if mutation=="leaf":next(iter(candidate["per_depfile_source_hashes"].values())).clear()
                with self.assertRaises(AssertionError):R["compare_compiled"](k,d,candidate,R["BUILD"])

    def test_selectors_and_registry(self):
        for k in ("native","fleet"):
            old=R["read"](R["OLD"]/k/"build.py",p["DIGESTS"][k][1])
            new=self.v[k+"/build.py"]
            selectors=set(self.joint["selectors"]) if k=="native" else set()
            self.assertEqual(len(selectors),16 if k=="native" else 0)
            self.assertEqual(p["exact_tests"](old)|selectors,p["exact_tests"](new))
            self.assertEqual(selectors,{t["name"] for t in self.rows[k]["additional_tests"]})
            self.assertFalse(set(R["donor"](k)[0]["additional_exact_tests"])&selectors)
        pair=self.v["qualify-pair.py"]
        for token in (b"len(selectors)==143==127+",b"fleet_test_execution_claimed=False",b"native_registry_test_prerequisite",
                      b"set(donor['additional_exact_tests'])|required==set(b['additional_exact_tests'])"):
            self.assertIn(token,pair)
        self.assertIn(R["sha"](pair).encode(),self.v["qualify.py"])

    def test_access_helper(self):
        q=R["helper"]()
        spec=json.loads(self.v["helper/sources.json"])
        self.assertEqual(spec["sources"],q["source_hashes"])
        self.assertEqual([t["name"] for t in self.rows["helper"]["additional_tests"]],q["tests"])
        self.assertEqual(len(q["tests"]),14)
        self.assertEqual(len(spec["dependency_hashes"]),9)
        self.assertEqual(len(spec["commands"]),2)
        for i,v in enumerate(spec["commands"]):
            self.assertEqual(v[0],spec["compiler"]["path"])
            self.assertEqual("--test" in v,bool(i))
            self.assertEqual({v[j+1].split("=",1)[1] for j,w in enumerate(v) if w=="--extern"},set(spec["dependency_hashes"]))
            self.assertEqual(v[-3],str(R["ACCESS_TREE"]/Path(R["ACCESS_MANIFEST"]).parent/"main.rs"))
            self.assertIn("--emit=link,dep-info",v)
        self.assertEqual(spec["commands"][0][-1],"/tmp/epoch253-r2-write-preflight")
        self.assertEqual(spec["commands"][1][-1],"/tmp/epoch253-write-tests")

    def test_wrong_paths_or_predecessor_are_rejected(self):
        for files in (["/abs"],["a/../b"],["a\nb"],["a","a"]):
            with self.assertRaises(AssertionError):R["blobs"](R["TREE"],R["BUILD"],files)
        for old in ({R["MOD"]:"0"*64},{R["MOD"]:"0"*64,R["ROUTE"]:"0"*64}):
            with self.assertRaises(AssertionError):R["translated"](old)
        with self.assertRaises(AssertionError):p["once"]("wrong","template","change")
        with self.assertRaises(AssertionError):p["once"]("duplicate duplicate","duplicate","change")
if __name__=="__main__":unittest.main()
