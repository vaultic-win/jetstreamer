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
        self.assertEqual(self.joint["predecessor_inputs"],864)
        self.assertEqual(self.joint["active_inputs"],871)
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
            self.assertEqual(row["physical_cpus"],list(range(8,12)))
            self.assertEqual(row["excluded_siblings"],list(range(72,76)))
            self.assertEqual(row["memory_bytes"],6<<30)
            self.assertEqual(row["persistent_bytes"],128<<20)
            self.assertEqual(row["maximum_seconds"],240 if role=="fleet" else 180)
            self.assertEqual(row["admission_release"],R["ref"](R["RELEASE"],R["RELEASE_SHA"]))
            s=self.v[role+"/admit.py"].decode()
            for needle in (row["unit"],Path(row["kit"]).name,R["RELEASE_SHA"],"MemorySwapMax=0",
                    "CPUAffinity=8-11","AllowedCPUs=8-11","PrivateNetwork=yes","CPUS={8,9,10,11}"):
                self.assertIn(needle,s)
            self.assertNotIn("20-23",s)
            for name in ("admit.py","build.py"):
                actor=self.v[role+"/"+name].decode()
                self.assertNotIn(str(p["OLD_TREE"]),actor)
                self.assertNotIn("{20,21,22,23}",actor)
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
            self.assertEqual(len(expected),{"native":335,"collector":149,"fleet":708}[k])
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
            self.assertEqual(sorted(map(len,leaves.values())),dict(native=[1,303,334],collector=[1,23,113,125],fleet=[303,359,415])[k])
            good=dict(source_revision=R["BUILD"],source_hashes=src)
            good[field]=leaves
            R["compare_compiled"](k,d,good,R["BUILD"])
            for mutation in ("revision","extra","file","missing","hash","leaf"):
                candidate=copy.deepcopy(good)
                if mutation=="revision":candidate["source_revision"]=R["RESTORED"]
                if mutation=="extra":candidate["source_hashes"]["new"]="0"*64
                if mutation=="file":candidate[field]["new.d"]={}
                if mutation=="missing":candidate["source_hashes"].pop(R["SOURCE"]+"/contract.rs")
                if mutation=="hash":candidate["source_hashes"][R["SOURCE"]+"/production-contract.json"]="0"*64
                if mutation=="leaf":next(iter(candidate[field].values())).clear()
                with self.assertRaises(AssertionError):R["compare_compiled"](k,d,candidate,R["BUILD"])

    def test_selectors_and_registry(self):
        for k in self.rows:
            old=R["read"](R["kit_for"](k)/"build.py",p["DIGESTS"][k][1])
            new=self.v[k+"/build.py"]
            selectors={t["name"] for t in self.joint["selectors"][k]}
            self.assertEqual(len(selectors),{"native":11,"collector":5,"fleet":3}[k])
            self.assertEqual(p["exact_tests"](old)|selectors,p["exact_tests"](new))
            self.assertEqual(selectors,{t["name"] for t in self.rows[k]["additional_tests"]})
            self.assertFalse(set(R["donor"](k)[0]["additional_exact_tests"])&selectors)
            for t in self.rows[k]["additional_tests"]:
                args=["--exact",t["name"],"--test-threads=1"]+(["--ignored"] if t["ignored"] else [])
                self.assertEqual(new.count(repr(args).encode()),1)
        pair=self.v["qualify.py"]
        for token in (b"len(selectors)==158==147+",b"fleet_test_execution_claimed=False",b"native_registry_test_prerequisite",
                      b"set(donor['additional_exact_tests'])|required==set(b['additional_exact_tests'])",
                      b"order=['native','collector','fleet']",b"source_manifest",b"compiled_depfiles",
                      b"order[:order.index(kind)]",b"reference",b"clean_success"):
            self.assertIn(token,pair)
        prior=R["pinned"](R["kit_for"]("fleet")/"native-registry-tests.json",R["FLEET_REGISTRY_SHA"])
        self.assertEqual(prior["native_acceptance"],self.rows["native"]["donor_acceptance"])
        self.assertEqual(len(prior["selectors"]),147)
        self.assertNotIn(R["REG_TEST"],prior["selectors"])

    def test_previous_dispatchers_and_actual_published_history(self):
        self.assertEqual(self.joint["prior_paths"],893)
        self.assertEqual(self.joint["published_paths"],928)
        self.assertIn(dict(name=R["REG_TEST"],ignored=False),self.rows["native"]["additional_tests"])
        current=R["git"](R["OP_TREE"],"rev-parse","HEAD").decode().strip()
        merged="15f3aacc2f1022335a732a1538c0599f41465183"
        for rev in (R["SHARED"],R["RESTORED"],R["old"]["RESTORED"]):
            R["git"](R["TREE"],"merge-base","--is-ancestor",rev,merged)
        R["git"](R["TREE"],"merge-base","--is-ancestor",merged,current)
        old_paths=R["old"]["old"]["aliases"]()
        actor=runpy.run_path(str(R["TREE"]/R["ACTOR"]))
        for k in self.rows:
            donor=R["donor"](k)[0]["source_hashes"]
            active=R["translated"](donor)
            delta={key for key in donor if active[key]!=donor[key]}
            self.assertEqual(delta,set(self.joint["aliases"])&set(donor))
            self.assertEqual(len(delta),dict(native=4,collector=3,fleet=5)[k])
            self.assertEqual(len(set(active)-set(donor)),4 if k=="collector" else 5)
            if k!="collector":
                published,prior=actor["mapped_rows"](active,donor,{"paths":self.joint["aliases"]},old_paths)
                self.assertEqual(R["blobs"](R["TREE"],current,published),published)
                self.assertEqual(R["blobs"](R["TREE"],R["old"]["RESTORED"],prior),prior)
                self.assertIn(R["old"]["ACTOR"],active)
                self.assertIn(R["D"]+"/epoch230_99698428_joint/dispatch.py",active)
                self.assertIn(R["D"]+"/epoch230_99698428_retained_v3/verify_private.py",active)
            else:
                self.assertIn(R["SOURCE"]+"/epoch-hashes.txt",active)
                self.assertIn(R["C"]+"/hourly266_115167580.rs",active)
                self.assertIn(R["C"]+"/hourly266_115161723.rs",active)

    def test_exact_admitter_round_trip(self):
        for k,row in self.rows.items():
            source=self.v[k+"/admit.py"].decode()
            role="native" if k=="collector" else k
            replacements=[
              (Path(row["kit"]).name,R["kit_for"](role).name),
              (row["unit"],"qa-foundation-"+R["kit_for"](role).name.removeprefix("horizon")+".service"),
              (str(R["RELEASE"]),str(R["old"]["RELEASE"])),
              (R["RELEASE_SHA"],R["old"]["RELEASE_SHA"]),
              ("266-115167580-v1020-"+k+"-compile-","230-99698428-after212-v1019-"+role+"-compile-")]
            for after,before in replacements:
                self.assertEqual(source.count(after),1)
                source=source.replace(after,before)
            self.assertEqual(source.encode(),R["read"](R["kit_for"](role)/"admit.py",p["DIGESTS"][role][0]))
        for key in ("seal-kits.py","qualify.py"):
            s=self.v[key].decode()
            self.assertIn(str(R["BASE"]),s)
            self.assertIn(self.summary["prepared"],s)
            self.assertIn(self.summary["joint_review"],s)
            self.assertNotIn("20-23",s)
        self.assertIn("{8,9,10,11}",self.v["seal-kits.py"].decode())
        self.assertIn("['AllowedCPUs']=='8-11'",self.v["qualify.py"].decode())

    def test_wrong_paths_or_predecessor_are_rejected(self):
        for files in (["/abs"],["a/../b"],["a\nb"],["a","a"]):
            with self.assertRaises(AssertionError):R["blobs"](R["TREE"],R["BUILD"],files)
        for name in (R["REG"],R["aliases"]()[R["REG"]]["compiled_copy"]):
            old={name:"0"*64}
            with self.assertRaises(AssertionError):R["translated"](old)
        with self.assertRaises(AssertionError):p["once"]("wrong","template","change")
        with self.assertRaises(AssertionError):p["once"]("duplicate duplicate","duplicate","change")
if __name__=="__main__":unittest.main()
