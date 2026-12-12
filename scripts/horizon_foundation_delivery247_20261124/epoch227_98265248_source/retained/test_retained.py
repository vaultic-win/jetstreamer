"""Exercise source overlays and fail-closed native proof checks without a compiler."""
import copy
import json
from pathlib import Path
from unittest.mock import patch
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bind_prefix as bind
import recipes

BASELINE="0702e4954c5e7bde508bfc59462dbffc045d138a"
REPO=HERE.parents[3]
CHECKPOINT_SOURCE=REPO/"jetstreamer-node/src/epoch227_checkpoint/retained_98257605-checkpoints.json"
RUSTFMT=Path("/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt")
WORKER_SRC="historical-runtime/v1_6_25/worker/src/runtime.rs"
PARENT_SRC="jetstreamer-node/src/epoch227_checkpoint.rs"


def fixture():
    hist=json.loads(CHECKPOINT_SOURCE.read_bytes())
    rows=copy.deepcopy(hist)
    final=dict(rows["98249569"],slot=98257605,accounts_hash=bind.ACCOUNTS,last_blockhash=bind.BLOCK,
               next_write_version=112208418754)
    rows["98257605"]=final
    manifest=dict(bootstrap=rows["98217355"], terminal=final, epoch=227,output_slot_start=98217356,output_slot_count=40250,
                  archive_sha256="a"*64,worker_executable_sha256=bind.WORKER,
                  emitted_raw_write_versions=dict(start=112109474228,end=112208418754))
    manifest["runtime"] = dict(runtime_profile="solana-v1.6.25",runtime_admission="candidate",
                             genesis_hash="5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d")
    manifest["bootstrap_archive_sha256"] = None
    return manifest,rows,dict(semantic_contract=dict(observed_retained_checkpoints=hist))


class RuntimeSourceTests(unittest.TestCase):
    def test_late_bound_prefix_rejects_edited_fields(self):
        m,rows,p=fixture()
        self.assertEqual(bind.prefix_rows(m,"a"*64,rows,p),rows)
        for field in ("archive_sha256","worker_executable_sha256","output_slot_start","output_slot_count"):
            bad=copy.deepcopy(m)
            bad[field]="b"*64 if isinstance(bad[field],str) else bad[field]+1
            with self.assertRaises(ValueError):
                bind.prefix_rows(bad,"a"*64,rows,p)
        for field in sorted(bind.SCHEMA):
            wrong=copy.deepcopy(rows)
            value=wrong["98257605"][field]
            wrong["98257605"][field]=False if value is True else (value+1 if type(value) is int else "11111111111111111111111111111111")
            with self.assertRaises(ValueError):
                bind.prefix_rows(m,"a"*64,wrong,p)
        with self.assertRaises(ValueError):
            bind.prefix_rows(dict(m,emitted_raw_write_versions=dict(start=112109474228,end=5)),"a"*64,rows,p)

    def test_refuses_foreign_receipt_before_open(self):
        with self.assertRaises(ValueError):
            bind.read(bind.ref(Path("/tmp/foreign"),"a"*64),bind.STRICT/"verified-drain.json")
        for h in ("0"*64,"","f"*63):
            with self.assertRaises(ValueError):
                bind.digest(h)
        for doc in ({},{"verified":False},{"verified":True,"publication_authorized":True}):
            with self.assertRaises(ValueError):
                bind.flags(doc,("verified",))

    def test_foreign_verifier_invocation_cannot_close(self):
        phase="verification"
        iid="a"*32
        unit="qa-foundation-227-98257605-private-verification-v1.service"
        complete_ref=bind.ref(bind.FULL/"completion.json","b"*64)
        launch_ref=bind.ref(bind.FULL/"launch.json","c"*64)
        drain=dict(verifier_invocation=iid,boot_id=bind.BOOT,verifier_drained=True,guarded_producer_closed=True,
                   publication_authorized=False,pid1={},pid1_success_cursor="fixture",launch=launch_ref,completion=complete_ref)
        complete=dict(launch=launch_ref,verifier_invocation=iid,producer_invocation=bind.IID)
        launch=dict(owner=dict(Id=unit,InvocationID=iid))
        with patch.object(bind,"verify_pid1"),patch.object(bind,"obj",side_effect=[drain,launch,complete]):
            self.assertEqual(bind.drained(bind.FULL,"a"*64,phase,bind.FULL/"completion.json")[2],complete)
        for bad in (dict(complete,verifier_invocation="b"*32), dict(complete,producer_invocation="f"*32),
                    dict(complete,launch=bind.ref(bind.STRICT/"launch.json","c"*64))):
            with patch.object(bind,"verify_pid1"),patch.object(bind,"obj",side_effect=[drain,launch,bad]):
                with self.assertRaises(ValueError):
                    bind.drained(bind.FULL,"a"*64,phase,bind.FULL/"completion.json")
        for changes in ({"verifier_drained":False},{"guarded_producer_closed":False},{"boot_id":"d"*32}):
            with patch.object(bind,"obj",return_value=dict(drain,**changes)):
                with self.assertRaises(ValueError):
                    bind.drained(bind.FULL,"a"*64,phase,bind.FULL/"completion.json")

    def test_vectors_keep_production_and_prior_features_separate(self):
        spec=recipes.qualification_worker()
        self.assertEqual(len(spec["commands"]),11)
        self.assertEqual([cmd[1] for cmd in spec["commands"]],["build"]+["test"]*10)
        for i,cmd in enumerate(spec["commands"]):
            self.assertEqual(cmd[cmd.index("--features")+1],recipes.HIST+(recipes.NEW if i<6 else recipes.OLD))
        p=recipes.parent_template()
        self.assertEqual(len(p["test_argv"]),14)
        self.assertEqual(sum("--ignored" in c for c in p["test_argv"]),2)
        self.assertIsNone(p["environment"]["JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256"])

    def test_overlay_applies_to_pinned_sources_and_preserves_feature_bounds(self):
        git=["git","-c","safe.directory="+str(REPO),"-C",str(REPO)]
        patches=[HERE/"worker.patch",HERE/"parent.patch"]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for patch in patches:
                for path in re.findall(r"^--- a/(\S+)",patch.read_text(),re.M):
                    dest=root/path
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(subprocess.check_output([*git,"show",BASELINE+":"+path]))
            subprocess.run(["git","apply","--check",*patches],cwd=root,check=True)
            subprocess.run(["git","apply",*patches],cwd=root,check=True)
            f=recipes.HIST+recipes.NEW
            parent=tomllib.loads((root/"jetstreamer-node/Cargo.toml").read_text())["features"]
            worker=tomllib.loads((root/"historical-runtime/v1_6_25/worker/Cargo.toml").read_text())["features"]
            self.assertEqual(parent[f],[recipes.ROOT_FEATURE])
            self.assertEqual(worker[f],["epoch227-v1-6-25-qualification"])
            for file in (WORKER_SRC,PARENT_SRC,"jetstreamer-node/src/main.rs","jetstreamer-node/build.rs",
                         "jetstreamer-node/src/epoch227_checkpoint/adjacent.rs"):
                subprocess.run([RUSTFMT,"--edition","2018" if file==WORKER_SRC else "2024","--config","skip_children=true","--emit","stdout",root/file],
                               stdout=subprocess.DEVNULL,check=True)
            w=(root/WORKER_SRC).read_text()
            self.assertIn("EPOCH227_98265248_END_EXCLUSIVE: u64 = 98_265_249",w)
            self.assertIn("EPOCH227_98257605_END_EXCLUSIVE: u64 = 98_257_606",w)
            for endpoint in (recipes.OLD,recipes.NEW):
                for selector in recipes.selectors(endpoint):
                    self.assertIn("fn "+selector.split("::")[-1]+"(",w)
            p=(root/PARENT_SRC).read_text()
            self.assertIn("retained_98265248::verify_expected_checkpoint(checkpoint)?",p)
            self.assertIn("if RETAINED_98265248 && slot == 98_257_605",p)
            self.assertIn('if RETAINED_98265248 {\n    98_265_248',p)
            self.assertEqual(len((HERE.parent/"checkpoint-names-retained.txt").read_text().splitlines()),7)
            node=(root/"jetstreamer-node/src/main.rs").read_text()
            self.assertTrue(any(f in l and "cfg(any" in l for l in node.splitlines()))
            for name in recipes.parent_template()["tests"][-3:]:
                self.assertIn("fn "+name.split("::")[-1]+"(",(HERE/"retained_98265248.rs").read_text())
            self.assertIn('include!("retained_98265248_identity.rs");',(HERE/"retained_98265248.rs").read_text())


if __name__=="__main__":
    unittest.main()
