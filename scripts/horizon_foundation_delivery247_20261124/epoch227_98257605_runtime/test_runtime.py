"""Offline receipt and renderer regression checks. No units or operational packages are created."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"controls.py"))
N, P = C["N"], C["P"]
ROOT = N["ROOT"]
digest = lambda value: hashlib.sha256(value.encode()).hexdigest()

class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = P["semantics"]()
        cls.pins = cls.source["evidence"]
        cls.docs = {key:json.loads(Path(item["path"]).read_bytes()) for key,item in cls.pins.items()}
        cls.new = json.loads(P["SOURCE"].read_bytes())
        cls.recipe = json.loads(P["RECIPE"].read_bytes())

    def test_genuine_predecessor(self):
        rows=self.source["observed_retained_checkpoints"]
        self.assertEqual([len(row) for row in rows.values()],[10]*5)
        self.assertEqual(self.source["range"]["positions"],40250)
        self.assertEqual(self.source["required_strict_overlap"]["positions"],32214)
        self.assertFalse(self.source["required_strict_overlap"]["normalization_authorized"])
        archive=self.docs["terminal"]["private_output"]
        self.assertEqual(Path(archive["path"]).stat().st_size,9651087734)

    def test_predecessor_rejections(self):
        args=[self.new,self.docs["terminal"],self.docs["poh"],self.docs["strict_result"],self.docs["manifest"]]
        for i,key,value in [(0,"observed_checkpoints",{}),(0,"bootstrap_slot",1),(1,"invocation_id","f"*32),
                            (1,"guard_drained",False),(1,"publication_authorized",True),(2,"positions",0),
                            (2,"full_poh_verified",False),(3,"successor_invocation","0"*32),
                            (3,"normalization_authorized",True),(4,"archive_sha256","0"*64),
                            (4,"terminal",args[4]["terminal"]|{"next_write_version":0})]:
            altered=copy.deepcopy(args);altered[i][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):
                P["validate_predecessor"](*altered)

    def test_worker_parent_packet(self):
        r=self.recipe
        wr=r["worker_acceptance"]|{"sha256":digest("synthetic worker receipt")}
        a=r["worker"]|{"sha256":digest("synthetic worker")}
        manifest={"path":"synthetic","sha256":digest("source manifest")}
        worker=dict(schema="foundation-227-98257605-worker-build-v1",tests_passed=10,cgroup_drained=True,
                    private_mount_namespace_drained=True,pid1_success="fixture",publication_authorized=False,replay_admitted=False,
                    source_manifest=manifest,artifact=a)
        binding=dict(schema="foundation-227-98257605-retained-worker-binding-v1",worker_acceptance=wr,worker=a,
                     source=r["source_census"],publication_authorized=False,replay_admitted=False,worker_source_manifest=manifest,
                     checkpoint_names=r["checkpoint_names"],predecessor_segment=r["predecessor_segment"])
        parent={"path":str(P["PARENT"]/"output/jetstreamer-node"),"sha256":digest("parent")}
        build=dict(source={"path":str(P["PARENT"]/"output/source.json"),"sha256":digest("build source")},invocation="a"*32,worker=a,parent=parent,tests=r["tests"],revision="b"*40)
        drain=dict(schema="foundation-227-98257605-parent-verified-drain-v1",
                   unit="qa-foundation-227-98257605-parent-build-dec12-v1.service",invocation=build["invocation"],source_revision=build["revision"],
                   pid1_success_cursor="fixture",tests_passed=True,mount_drained=True,cgroup_drained=True,worker=a,parent=parent,
                   source=build["source"],tests=r["tests"],cargo_artifact_readback={"all_declared_files_verified":True},replay_admitted=False,publication_authorized=False)
        args=[r,drain,build,worker,wr,binding]
        self.assertEqual(N["template_fields"](*args)["worker"],a)
        for i,k,v in [(0,"tests",[]),(1,"schema","older"),(1,"cgroup_drained",False),(2,"invocation","b"*32),
                      (2,"source",{}),(3,"tests_passed",9),(3,"publication_authorized",True),(5,"worker",{}),
                      (5,"worker_source_manifest",{}),(5,"predecessor_segment",{})]:
            altered=copy.deepcopy(args);altered[i][k]=v
            with self.subTest(field=k),self.assertRaises(AssertionError):N["template_fields"](*altered)

    def test_namespace_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage=Path(tmp);raw=C["encode"](self.source)
            (stage/"source-preparation.json").write_bytes(raw)
            (stage/"parent-contract.json").write_bytes(C["encode"](self.recipe))
            src=N["mapped_contract"]({},hashlib.sha256(raw).hexdigest())
            (stage/"contract.py").write_text(src);ns=runpy.run_path(str(stage/"contract.py"))
            self.assertTrue(ns["semantic_fields"](ns["SEMANTICS"]))
            self.assertTrue(ns["resource_fields"](ns["LIMITS"]))
            texts={f:(ROOT/f).read_text() for f in ns["EXECUTION_FILES"]}
            self.assertTrue(ns["execution_order_fields"](texts,{f:digest(t) for f,t in texts.items()}))
            argv=ns["exact_argv"]("node")
            self.assertIn("--qualification-end-slot=98257605",argv)
            self.assertIn("98257605",ns["UNIT"]);self.assertEqual(ns["KIT"],P["KIT"])
            self.assertIn("retained-98257605-v1",str(ns["ROOT"]))
            self.assertIn("6 snapshot hash(es)",N["fixture_text"]())
            self.assertIn("5 post-bootstrap checkpoint(s)",N["fixture_text"]())

    def test_generated_sources(self):
        # Previous receipts supply only the schema shape; test-only digests cannot satisfy CLI receipt checks.
        d=copy.deepcopy(self.docs["namespace"]);s=copy.deepcopy(self.docs["scope"])
        ns=digest("synthetic namespace");guard=digest("synthetic guard acceptance")
        d.update(scope={"sha256":digest("scope")},invocation="9"*32,node={"sha256":digest("node")},worker={"sha256":digest("worker")})
        s["source"]["native_release"]={"path":str(P["BASE"]/"synthetic/native-roster-release.json"),"sha256":digest("native")}
        g={"guard":{"sha256":digest("guard")}}
        src,m=C["bindings"](d,s,g,self.source,ns,guard)
        self.assertEqual(src["schema"],"foundation-epoch227-98257605-retained-source-preparation-v1")
        m.update({"578c09181694c727a0de1064c09f7f30a504046b34f26984ce3f81e021c2ed63":digest("profile"),
                  "49cc01a5c06422a22e788e5b1adba3afd8dc7e8904a22082d9c34662d30af2b8":digest("fixture"),
                  "961eb5bc2d92e4a3dde3d320447e37aa249ee2102882b4b3d7b8aaff77cd9b58":digest("next launch"),
                  "d5adf5a7ad5343d680a435057bb8096a":"2"*32,"2580f48d7bcd40d19d21a33a72d6f8dc":"3"*32})
        startup=C["startup_source"](d,s,src,m);replay=C["replay_sources"](m);verification=C["verify_sources"](m,src)
        self.assertEqual((len(startup),len(replay),len(verification)),(10,7,10))
        for name,raw in (startup|replay|verification).items():
            if name.suffix==".py":ast.parse(raw)
            if name.suffix==".rs":
                subprocess.run(["/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt","--edition","2024","--config","skip_children=true","--emit","stdout"],input=raw,stdout=subprocess.DEVNULL,check=True)
        nr=(C["NATIVE"]/"checkpoint227/retained98257605.rs")
        self.assertIn(d["invocation"].encode(),replay[nr]);self.assertIn(ns.encode(),replay[nr])
        self.assertIn(self.pins["poh_drain"]["sha256"].encode(),replay[nr])
        shared=replay[C["NATIVE"]/"checkpoint227.rs"].decode()
        self.assertIn('self.unit == RETAINED_98257605.unit { "16-19,28-31" }',shared)
        self.assertIn('self.unit == RETAINED_98249569.unit { 36 }',shared)
        self.assertIn('self.unit == RETAINED_98257605.unit { 26 }',shared)
        self.assertIn('self.unit == RETAINED_98257605.unit { ("27", "27,91") }',shared)
        self.assertIn(b'AllowedCPUs=16-19,28-31',replay[C["NEW"]/"launch.py"])
        self.assertIn(b'CPUAffinity=27',replay[C["NEW"]/"launch.py"])
        self.assertIn(b'AllowedCPUs=26',startup[C["NEW"]/"startup-controller.py"])
        self.assertIn(b'CPUS={28,29,27}',verification[C["NEW"]/"install_verification.py"])
        self.assertIn(b'("27", "27,91")',verification[C["NATIVE"]/"verification_handoff.rs"])
        self.assertIn(digest("next launch").encode(),verification[C["NEW"]/"compiler_fit.py"])
        comparator=verification[C["COLLECTOR"]/"checkpoint227_overlap/retained98257605.rs"]
        for pin in (self.pins["launch"]["sha256"],self.pins["terminal"]["sha256"],self.pins["poh"]["sha256"],digest("next launch"),digest("profile"),digest("worker")):
            self.assertIn(pin.encode(),comparator)
        self.assertIn(b'112_208_418_753',comparator)
        self.assertEqual(json.loads(verification[Path('jetstreamer-node/src/epoch227_checkpoint/retained_98257605-checkpoints.json')]),self.new["observed_checkpoints"])
        opaque="ab1500"+"e"*58
        self.assertEqual(C["translate"](opaque,m),opaque)

if __name__=="__main__":unittest.main()
