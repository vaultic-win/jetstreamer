"""Inert checks. Only operator source, approved historical JSON and source blobs."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
OP = runpy.run_path(str(HERE / "operate.py"))
GATE = runpy.run_path(str(HERE / "joint_gate.py"))
ACTOR = runpy.run_path(str(HERE / "build.py"))
ADMIT = runpy.run_path(str(HERE / "admit.py"))
JOINT_PATH = HERE.parent / "joint_264_229_v1012/joint_pair.py"
J = runpy.run_path(str(JOINT_PATH))
CPU = {20, 21, 22, 23}
GIB = 1 << 30


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture():
    receipt = {"observer": "obs", "fleet": "fleet"}
    cap = dict(fits=True, candidate_total_memory_bytes=0, candidate_disk_bytes=0,
               protected_226_suffix_state="verified-closed", verification_handoff_disk_bytes=0,
               combined_host_and_periodic_memory_reserve_bytes=GIB,
               required_hard_memory_bytes=3*GIB, required_remaining_memory_bytes=2*GIB,
               host_total_memory_bytes=100*GIB, available_memory_bytes=80*GIB,
               available_disk_bytes=1024*GIB, required_disk_bytes=60*GIB)
    view = dict(completion="report", **receipt, capacity=cap, schema="foundation-active-capacity-census-v1",
                verification_handoffs={}, checkpoint_227_controllers=[], periodic_guards={},
                owners={"test": dict(systemd=dict(Id="test",MemoryMax=str(2*GIB),MemorySwapMax="0",
                        AllowedCPUs="8-15"),memory_current_bytes=GIB)},
                publication_authorized=False, admission_issued=False, remote_mutations=False, r2_mutations=False)
    fit = dict(registered_controller_227=None, owners=["test"], guards=[], auxiliary={},
               cpus=sorted(CPU), siblings=[84,85,86,87], ram_bytes=4*GIB, persistent_bytes=GIB//2,
               extra_266_disk=0, held_and_auxiliary_ram_bytes=GIB,
               held_mounts={"retained":dict(application_ram_bytes=GIB,active=False)},
               margins=dict(hard_ram=92*GIB,available_ram=73*GIB,disk=958*GIB))
    return view, fit, receipt


def check(view, fit, receipt):
    return GATE["check_fit"](view,fit,"report",lambda _:receipt,CPU,4*GIB,GIB//2,J["stages"],J["mask"])


class Tests(unittest.TestCase):
    def test_roots_and_sources(self):
        self.assertEqual(OP["OPERATOR"],HERE)
        self.assertEqual(OP["OPERATOR"].parents[2],HERE.parents[2])
        files=OP["inputs"](HERE)
        source=json.loads(files["sources.json"])
        self.assertEqual(hashlib.sha256(files["sources.json"]).hexdigest(),ACTOR["PLAN"])
        self.assertEqual(source["checkout"],str(ACTOR["TREE"]))
        self.assertEqual(ACTOR["REV"],OP["REV"])
        self.assertEqual(ACTOR["UNIT"],OP["UNIT"])
        self.assertEqual(ACTOR["KIT"],OP["KIT"])
        OP["blobs"](OP["REV"],source["source_hashes"])

    def test_exact_historical_donor(self):
        source=json.loads(OP["inputs"](HERE)["sources.json"])
        OP["check_donor"](source)
        for path in (("compiler_commands",2),("normal_tests",ACTOR["BINS"][0]),
                     ("additional_exact_tests",ACTOR["BINS"][1]),("features",),("dependencies",),
                     ("donor_static_command",)):
            changed=copy.deepcopy(source)
            if len(path)==1:
                changed[path[0]]=None
            else:
                changed[path[0]][path[1]]=None
            with self.assertRaises(AssertionError):
                OP["check_donor"](changed)

    def test_executable_vectors(self):
        src=json.loads(OP["inputs"](HERE)["sources.json"])
        self.assertEqual(list(map(lambda key:len(src["normal_tests"][key]["must_pass"]), ACTOR["BINS"])),[7,12,13])
        for i,c in enumerate(src["compiler_commands"]):
            name=ACTOR["BINS"][i//2]+("-tests" if i%2 else "")
            target=ACTOR["OUT"]/name
            self.assertIn(f"--emit=dep-info={target}.d,link={target}",c)
            self.assertEqual(c.count("--extern"),6)
            self.assertEqual("--test" in c,bool(i%2))
            self.assertEqual(c[4],str(OP["TREE"]/"tools"/ACTOR["BINS"][i//2]/"src/main.rs"))
        self.assertEqual(src["static_command"],[str(ACTOR["OUT"]/OP["BIN"]),"--check-epoch253-custody"])
        self.assertEqual(len({r["must_pass"] for r in src["additional_exact_tests"].values()}),3)
        for path in ("admit.py","operate.py","build.py"):
            text=(HERE/path).read_text()
            self.assertNotIn("--reconcile-epoch253",text)
            self.assertNotIn("--epoch253",text)

    def test_candidate_identity(self):
        for key in ("KIT","UNIT","RELEASE"):
            self.assertEqual(OP[key],ADMIT[key])
        self.assertEqual(GATE["V3"][3],OP["SHA_V3"])
        self.assertEqual(GATE["V3"][3],ACTOR["RELEASE"])
        self.assertEqual(J["arguments"](*GATE["V3"])["release"]["path"],str(ADMIT["RELEASE"]))
        self.assertEqual(ADMIT["CPUS"],CPU)
        self.assertEqual((ADMIT["RAM"],ADMIT["DISK"],ADMIT["DURATION"]),(4*GIB,GIB//2,180))
        self.assertIn(sha(HERE/"joint_gate.py"),(HERE/"admit.py").read_text())

    def test_current_projection_and_only_four_candidate_changes(self):
        for name,digest in GATE["SUPPORT"].items():
            path=JOINT_PATH if name=="joint_pair.py" else HERE.parent/"epoch212_91685157_parent"/name
            self.assertEqual(sha(path),digest)
        method=JOINT_PATH.read_text().split("def check_fit(")[-1]
        actual=(HERE/"joint_gate.py").read_text().split("def check_fit(")[-1]
        self.assertEqual(actual.replace("bound,cpus,ram,disk,stages,mask):","bound,cpus,ram,disk):")
                         .replace("set(cpus) == {20,21,22,23}","set(cpus) in ({16,17},{20,21})"),method)

    def test_full_fit_and_omitted_zero(self):
        c,f,r=fixture()
        self.assertEqual(check(c,f,r),f)
        c["capacity"]["active_delivery_256_evidence_bytes"]=0
        self.assertEqual(check(c,f,r),f)
        for bad in (-1,GIB,False):
            c["capacity"]["active_delivery_256_evidence_bytes"]=bad
            with self.assertRaises(AssertionError):
                check(c,f,r)

    def test_capacity_smt_and_receipt_mutations(self):
        for mutate in (
            lambda c,f,r:f.update(owners=[]),lambda c,f,r:f.update(held_and_auxiliary_ram_bytes=0),
            lambda c,f,r:c["owners"]["test"]["systemd"].update(AllowedCPUs="84-87"),
            lambda c,f,r:c["owners"]["test"]["systemd"].update(AllowedCPUs="23"),
            lambda c,f,r:f.update(siblings=[84,85]),lambda c,f,r:r.update(fleet="foreign"),
            lambda c,f,r:c.update(publication_authorized=True),
            lambda c,f,r:f["margins"].update(hard_ram=95*GIB),lambda c,f,r:f["margins"].update(disk=-1)):
            c,f,r=fixture()
            mutate(c,f,r)
            with self.assertRaises(AssertionError):
                check(c,f,r)


if __name__=="__main__":
    assert __debug__
    unittest.main(verbosity=2)
