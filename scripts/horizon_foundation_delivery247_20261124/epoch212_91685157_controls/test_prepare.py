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
        self.assertEqual(len(self.v),19)
        self.assertEqual(self.summary["aggregate_sha256"],R["sha"](R["encode"]({k:R["sha"](v) for k,v in self.v.items()})))
        self.assertFalse(self.summary["publication_authorized"])
        self.assertFalse(self.summary["compiler_started"])
        self.assertEqual(self.joint["predecessor_inputs"],854)
        self.assertEqual(self.joint["active_inputs"],863)
        self.assertEqual(len(self.joint["aliases"]),8)
        self.assertEqual(set(self.rows),{"native","collector","fleet"})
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
            self.assertEqual(row["physical_cpus"],list(range(20,24)))
            self.assertEqual(row["excluded_siblings"],list(range(84,88)))
            self.assertEqual(row["memory_bytes"],6<<30)
            self.assertEqual(row["persistent_bytes"],128<<20)
            self.assertEqual(row["maximum_seconds"],240 if role=="fleet" else 180)
            self.assertEqual(row["admission_release"],R["ref"](R["RELEASE"],R["RELEASE_SHA"]))
            s=self.v[role+"/admit.py"].decode()
            for needle in (row["unit"],Path(row["kit"]).name,R["RELEASE_SHA"],"MemorySwapMax=0",
                    "CPUAffinity=20-23","AllowedCPUs=20-23","PrivateNetwork=yes","CPUS={20,21,22,23}"):
                self.assertIn(needle,s)
            self.assertNotIn("48-51",s)
            for name in ("admit.py","build.py"):
                actor=self.v[role+"/"+name].decode()
                self.assertNotIn(str(p["OLD_TREE"]),actor)
                self.assertNotIn("{48,49,50,51}",actor)
                self.assertIn(row["unit"],actor)
            self.assertEqual(R["sha"](self.v[role+"/account_controller.py"]),R["PROJECT"])

    def test_exact_commands_and_hashes(self):
        for k in self.rows:
            old=R["pinned"](R["kit_for"](k)/"sources.json",p["DIGESTS"][k][2])
            spec=json.loads(self.v[k+"/sources.json"])
            collector=k=="collector"
            self.assertEqual(len(spec["commands"]),5 if collector else 3)
            self.assertEqual(len(spec["dependency_hashes"]),56 if collector else 34)
            self.assertEqual(spec["dependency_hashes"],old["dependency_hashes"])
            prior=p["V3_TREE" if collector else "OLD_TREE"]
            self.assertEqual(spec["commands"],[[a.replace(str(prior),str(R["TREE"])) for a in v] for v in old["commands"]])
            self.assertEqual(spec["revision" if collector else "source_revision"],R["BUILD"])
            d=R["donor"](k)[0]
            self.assertEqual(self.rows[k]["donor_acceptance"],self.joint["history"]["donors"][k]["acceptance"])
            expected=R["translated"](d["source_hashes"])
            self.assertEqual(len(expected),{"native":329,"collector":145,"fleet":702}[k])
            key="source_paths" if collector else "sources"
            self.assertTrue(set(old[key])<=set(spec[key]))
            self.assertTrue(expected.items()<=spec[key].items())
            self.assertEqual(len(spec[key]),self.rows[k]["descriptor"]["sources"])

    def test_deps_reject_revision_input_and_leaf_drift(self):
        for k in self.rows:
            d=R["donor"](k)[0]
            src=R["translated"](d["source_hashes"])
            field=R["leaves"](k)
            leaves={a:R["translated"](b) for a,b in d[field].items()}
            self.assertEqual(sorted(map(len,leaves.values())),dict(native=[1,297,328],collector=[1,23,109,121],fleet=[297,357,413])[k])
            good=dict(source_revision=R["BUILD"],source_hashes=src)
            good[field]=leaves
            R["compare_compiled"](k,d,good,R["BUILD"])
            for mutation in ("revision","extra","file","missing","hash","leaf"):
                candidate=copy.deepcopy(good)
                if mutation=="revision":candidate["source_revision"]=R["RESTORED"]
                if mutation=="extra":candidate["source_hashes"]["new"]="0"*64
                if mutation=="file":candidate[field]["new.d"]={}
                if mutation=="missing":candidate["source_hashes"].pop(R["SOURCE"]+"/verified_prefix.rs")
                if mutation=="hash":candidate["source_hashes"][R["S"]+"/source-prospect.json"]="0"*64
                if mutation=="leaf":next(iter(candidate[field].values())).clear()
                with self.assertRaises(AssertionError):R["compare_compiled"](k,d,candidate,R["BUILD"])

    def test_selectors_and_registry(self):
        for k in self.rows:
            old=R["read"](R["kit_for"](k)/"build.py",p["DIGESTS"][k][1])
            new=self.v[k+"/build.py"]
            selectors={t["name"] for t in self.joint["selectors"][k]}
            self.assertEqual(len(selectors),{"native":3,"collector":9,"fleet":2}[k])
            self.assertEqual(p["exact_tests"](old)|selectors,p["exact_tests"](new))
            self.assertEqual(selectors,{t["name"] for t in self.rows[k]["additional_tests"]})
            self.assertFalse(set(R["donor"](k)[0]["additional_exact_tests"])&selectors)
            for t in self.rows[k]["additional_tests"]:
                args=["--exact",t["name"],"--test-threads=1"]+(["--ignored"] if t["ignored"] else [])
                self.assertEqual(new.count(repr(args).encode()),1)
        pair=self.v["qualify.py"]
        for token in (b"len(selectors)==146==143+",b"fleet_test_execution_claimed=False",b"native_registry_test_prerequisite",
                      b"set(donor['additional_exact_tests'])|required==set(b['additional_exact_tests'])",
                      b"order=['native','collector','fleet']",b"source_manifest",b"compiled_depfiles",
                      b"order[:order.index(kind)]",b"reference",b"clean_success"):
            self.assertIn(token,pair)
        prior=R["pinned"](R["kit_for"]("fleet")/"native-registry-tests.json",R["FLEET_REGISTRY_SHA"])
        self.assertEqual(prior["native_acceptance"],self.rows["native"]["donor_acceptance"])
        self.assertEqual(len(prior["selectors"]),143)
        self.assertTrue(set(prior["selectors"])<=set(R["donor"]("native")[0]["additional_exact_tests"]))

    def test_interlocking_hashes(self):
        for key in ("seal-kits.py","qualify.py"):
            code=self.v[key]
            for name in ("prepared-kits.json","joint-review.json"):
                self.assertIn(R["sha"](self.v[name]).encode(),code)
            self.assertIn(R["sha"](Path(__file__).with_name("review.py").read_bytes()).encode(),code)
            self.assertIn(R["BUILD"].encode(),code)
            self.assertIn(R["RESTORED"].encode(),code)
            self.assertNotIn(b"helper-installed.json",code)
            self.assertIn(b"['review'](online=True)",code)

    def test_replay_and_delivery_provenance(self):
        for k in self.rows:
            old=R["donor"](k)[0]["source_hashes"]
            projected=R["translated"](old)
            self.assertIn(R["SOURCE"]+"/verified_prefix.rs",projected)
            if k=="collector":
                self.assertIn(R["C"]+"/hourly212_91685157.rs",projected)
                self.assertIn(R["D"]+"/epoch212_91677935_source/finalized.bits",projected)
                continue
            self.assertIn(R["SOURCE"]+"/lineage.rs",projected)
            self.assertIn(R["SOURCE"]+"/verify_private.py",projected)
            name=R["X"]+"/publication253.rs"
            self.assertEqual(old[name],projected[name])

    def test_wrong_paths_or_predecessor_are_rejected(self):
        for files in (["/abs"],["a/../b"],["a\nb"],["a","a"]):
            with self.assertRaises(AssertionError):R["blobs"](R["TREE"],R["BUILD"],files)
        for name in self.joint["aliases"]:
            old={name:"0"*64}
            with self.assertRaises(AssertionError):R["translated"](old)
        with self.assertRaises(AssertionError):p["once"]("wrong","template","change")
        with self.assertRaises(AssertionError):p["once"]("duplicate duplicate","duplicate","change")
if __name__=="__main__":unittest.main()
