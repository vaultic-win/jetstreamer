"""Offline checks for preserved resources, seal membership and launch behavior."""
import ast
import copy
import json
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
L=runpy.run_path(str(HERE/"launch.py"))
D=runpy.run_path(str(HERE/"dispatch.py"))
I=runpy.run_path(str(HERE/"install.py"))
P=runpy.run_path(str(HERE/"prepare.py"))

class Operator(unittest.TestCase):
    def test_preserves_all_eleven_operational_function_bodies(self):
        path="scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3_producer_charges/launch.py"
        raw=subprocess.check_output(["git","-c","safe.directory="+str(TREE),"-C",str(TREE),"show","809407dcebb145c70cca583bdf1234884e2d1f09:"+path])
        def functions(body):return {f.name:ast.dump(f,include_attributes=False) for f in ast.parse(body).body if isinstance(f,ast.FunctionDef)}
        before,after=functions(raw),functions((HERE/"launch.py").read_bytes())
        for name in ("protected_floor","require_turnover","verification_support","held_receiver_ram","match_live","check_scope","trusted_collector","runner_plan","start","require_startup_scope","main"):
            self.assertEqual(before[name],after[name],name)
    def test_original_execution_and_verifier_scope_preserved(self):
        self.assertEqual(L["PROFILE"]["sha256"],D["PROFILE"])
        self.assertEqual(L["STARTUP"]["sha256"],"ee62388b0025b5c7e3b00469eb9a9887f50316311e0bcfaf7ca78e04b5e6a4fb")
        self.assertEqual(L["VERIFIER_INSTALL_PATH"],D["STATE"]/"installation.json")
        self.assertEqual(L["VERIFIER"],D["DISPATCH"])
        self.assertEqual(L["PHYSICAL"],set(range(28,36))|set(range(92,100)))
        self.assertEqual(L["FLAG"],"--retained264-114149276-startup3-disk-quote")
    def test_seal_rejects_foreign_destination_members_and_authority(self):
        scope=D["ref"](I["STATE"]/"dispatch-scope.json","a"*64);seal={"path":"/seal","sha256":"b"*64}
        members=[dict(name=name,sha256="c"*64) for name in ("verify-private.py","dispatch-scope.json","install.py",D["DISPATCH"])]
        good=dict(schema="jetstreamer-sealed-deployment-receipt-v1",destination=str(I["STATE"]),sealer_sha256=I["SEALER_SHA"],members=members,
            publication_authorized=False,replay_launch_authorized=False,r2_mutations=False,remote_mutations=False)
        def check(doc):
            h={"bound":lambda r:doc,"reference":lambda p:scope};d={"DISPATCH":D["DISPATCH"],"checked":lambda p,digest:None}
            I["validate_seal"](h,d,scope,seal)
        check(good)
        cases=[("destination","/foreign"),("sealer_sha256","0"*64),("members",members[:-1]),("members",members+[members[0]])]
        cases += [(key,True) for key in ("publication_authorized","replay_launch_authorized","r2_mutations","remote_mutations")]
        for key,value in cases:
            doc=copy.deepcopy(good);doc[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):check(doc)
    def test_no_automatic_production_in_preparation_or_installer(self):
        source=(HERE/"install.py").read_text()
        self.assertNotIn('"systemd-run"',source)
        self.assertNotIn('"start"',source)
        self.assertIn('inactive(h,d,v);assert link_identity(link)==before',source)
        self.assertIn('os.rename(link,held)',source)
        self.assertIn('link_identity(held)==before',source)
        self.assertIn('d["installed"](v,h,scope_ref)',source)
    def test_launch_requires_confirmed_dispatch_before_quote(self):
        tree=ast.parse((HERE/"launch.py").read_text());standing=next(f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="standing")
        text=ast.get_source_segment((HERE/"launch.py").read_text(),standing)
        for field in ("verified_installation","dispatcher_scope","dispatcher_installation","candidate_memory_bytes","candidate_home_bytes"):
            self.assertIn(field,text)
        self.assertIn('ops["drained"](name)',text)
    def test_prepared_json_is_stably_bound(self):
        self.assertEqual(P["data"]({"b":2,"a":1}),P["data"]({"a":1,"b":2}))
        self.assertTrue(P["data"]({}).endswith(b"\n"))

if __name__=="__main__":unittest.main()
