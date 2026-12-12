"""Local Git, closed small receipts and in-memory inputs only. Never dispatch a service."""
import ast
import copy
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
Q=SimpleNamespace(**runpy.run_path(str(HERE/"review_production.py")))
O,G,P=Q.O,Q.G,Q.P
R=O.R
A=R.A


def read_json(name):
    return json.loads((HERE/name).read_bytes())


def changed(doc,keys,value):
    row=copy.deepcopy(doc)
    node=row
    for k in keys[:-1]:
        node=node[k]
    node[keys[-1]]=value
    return row


class Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=P.history()
        cls.packet=cls.old[3]
        cls.candidate=cls.old[1]
        cls.bodies=O.templates()
        cls.donors={role:Q.donor(role) for role in Q.DONORS}

    def rejects(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):
            fn(*args)

    def test_closed_projection(self):
        record=A.review()
        self.assertEqual(record,read_json("projection.json"))
        self.assertEqual(record["historical_guard_files"],1997)
        self.assertEqual(A.TREE,384<<30)
        self.assertEqual(A.TOTAL_DISK,423188496384)
        self.assertEqual(A.TOTAL_RAM,209916526592)
        self.assertGreater(record["forecast"]["margin_over_high_bytes"],58<<30)
        self.assertTrue(set(A.CPUS+A.SIBLINGS).isdisjoint({*range(0,36),*range(48,64),*range(64,100),*range(112,128)}))
        self.assertFalse(record["live_capacity_measured"] or record["admission_issued"])

    def test_strict_budget_from_closed_metadata(self):
        h=A.verifier_timing(self.old)
        self.assertEqual(h,read_json("verifier-timing.json"))
        self.assertEqual(h["projected_seconds"],dict(full=602,strict=2666))
        self.assertLess(h["full_timeout_seconds"]+h["strict_timeout_seconds"],h["runtime_max_seconds"])
        s=self.bodies[G.ACTOR]
        for field in ("timeout=1800","timeout=4350","RuntimeMaxSec=6600","AllowedCPUs=38-39","MemoryMax=5G"):
            self.assertIn(field,s)
        service=O.module("prepare_verification.py")
        units=service.render("b"*64)
        self.assertEqual(set(units),{service.DISPATCH,service.COLLECT})
        for raw in units.values():
            self.assertIn("AllowedCPUs=45",raw)
            self.assertIn("RuntimeMaxSec=180",raw)
        self.rejects(service.render,"")

    def test_previous_chain_and_target(self):
        c=self.candidate
        self.assertEqual(c["target_blockhash"],O.E.HASH)
        self.assertIn(O.E.TERMINAL,c["target_metadata"]["metadata"]["name"])
        self.assertEqual(c["required_checkpoint_chain"],read_json("checkpoint-chain.json"))
        self.assertEqual(c["required_strict_scope"],dict(first_slot=99665645,last_slot=99689371,positions=23727,
            blocks=22500,skips=1227,raw_write_start=117325814527,raw_write_end_exclusive=117404387187,
            all_record_fields_required=True,raw_write_translation=False))
        closure=c["closed_predecessor"]
        for key in ("terminal","completion","drain"):
            self.assertIn(closure[key]["sha256"],self.bodies[O.SEMANTICS])
        t,full,strict,drain=(P.D.bound(closure[k]) for k in ("terminal","full_poh","strict_overlap","drain"))
        self.assertEqual(t["invocation_id"],P.UPSTREAM)
        self.assertEqual(t["private_output"]["bootstrap_checkpoint"],c["cold"])
        self.assertEqual(t["private_output"]["terminal_checkpoint"],c["seam"])
        self.assertEqual(full["verifier_invocation"],P.VERIFIER)
        self.assertEqual(drain["verifier_invocation"],P.VERIFIER)
        self.assertEqual(strict["successor"],closure["terminal"])
        self.assertEqual(strict["successor_full_poh"],closure["full_poh"])
        self.assertEqual(strict["raw_write_end_exclusive"],117377034019)
        self.assertEqual(strict["positions"],15540)

    def test_recorded_census_metadata(self):
        p=self.packet
        prior=P.D.bound(p["prior_packet"])
        a,b=(P.D.bound(p[k]) for k in ("prefix_source","suffix_source"))
        mid,end=(P.D.bound(k["census"]) for k in (prior,p))
        self.assertEqual(a["edges"]["99673304"],b["edges"]["99673304"])
        self.assertEqual(b["edges"]["99681184"]["blockhash"],mid["edges"]["99681184"]["blockhash"])
        self.assertEqual(end["predecessor_source"]["sha256"],p["prior_prospect"]["sha256"])
        self.assertTrue(all(x["raw_index"]==p["index"] for x in (a,b,mid,end)))
        self.assertEqual(end["edges"]["99698428"]["blockhash"],O.E.HASH)
        self.assertEqual(end["edges"]["99689372"]["previousBlockhash"],self.candidate["seam"]["last_blockhash"])
        self.assertEqual((len(mid["pages"]),len(end["pages"])),(32,36))
        self.assertEqual((mid["indexed_bytes"],end["indexed_bytes"]),(6754317552,7281684804))

    def test_refresh_rejects_any_metadata_drift(self):
        receipt=R.read(R.REFRESH)
        self.assertEqual(R.refresh(self.candidate,receipt),R.REFRESH)
        for k in receipt["object_identity"]:
            self.rejects(R.refresh,self.candidate,changed(receipt,("object_identity",k),"foreign"))
        for k,v in (("payload_bytes_read",1),("authenticated_match",False),("publication_authorized",True)):
            self.rejects(R.refresh,self.candidate,changed(receipt,(k,),v))

    def test_fixture_version_and_pins(self):
        for phase in (P.NEG,P.EOF):
            self.assertTrue(str(P.kit(phase)).endswith("dec12-v3"))
            self.assertTrue(P.root(phase).name.endswith("fixture-v3"))
            self.rejects(R.pin,phase,"0"*64)
            self.rejects(R.pin,phase,"unverified")
        for name in (O.SEMANTICS,O.H+"disk_startup.py"):
            self.assertIn("99698428-retained-workerless-dec12-v3",self.bodies[name])
        self.assertEqual(R.ROOT,P.PRODUCTION)
        self.rejects(O.pins,{})
        old=R.read(self.packet["profile"])
        self.rejects(O.pins,{"profile.json":self.packet["profile"],"preflight.json":self.packet["profile"],"recorded-extent.json":old["extent"]})

    def test_previous_failure_cannot_qualify(self):
        failed=P.previous_parent_failure()
        self.rejects(R.identity,failed,P.NEG,None,self.candidate)
        self.rejects(R.identity,failed,P.EOF,P.FAILED,self.candidate)
        self.rejects(R.identity,self.old[-1],P.NEG,None,self.candidate)

    def test_control_inputs(self):
        pair=P.controls(P.INTEGRATION)
        self.assertEqual(pair["reader_path_count"],77)
        self.assertEqual(pair["cpu_correction"]["restored_inputs"],836)
        self.assertEqual(pair["native_release"],P.REFS["release"])
        self.assertEqual(O.digest((HERE/"source_gate.py").read_bytes()),"0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1")
        self.assertEqual(O.digest((HERE/"account_controller.py").read_bytes()),P.PROJECTOR["sha256"])
        for label in ("launch.py","verify_private.py"):
            self.assertIn(P.PROJECTOR["sha256"],self.bodies[O.H+label])
            self.assertIn("held_receiver_ram",self.bodies[O.H+label])

    def test_no_prior_paths_lost(self):
        self.assertEqual(len(self.bodies),14)
        for path in G.CANONICAL:
            self.assertEqual(O.digest(O.tree_git("show",O.DONOR+":"+path)),O.PRIOR[path])
            self.assertNotEqual(self.bodies[path].encode(),O.tree_git("show",G.BASE+":"+path))
            self.assertNotIn(G.SUPPLEMENTS[path],self.bodies)
        self.assertEqual(O.digest(self.bodies[O.D].encode()),O.PRIOR[O.D])
        for path in O.COPIED.values():
            for stem in ("99698428","99689371","91677935","115161723"):
                self.assertIn(stem,self.bodies[path])
        for name,text in self.bodies.items():
            if name.endswith(".py"):
                ast.parse(text)
            self.assertNotIn("99698428-retained-workerless-dec12-v2",text)
        self.assertIn("foundation-epoch230-{}-retained-disk-terminal-v2",self.bodies[O.F])
        self.assertIn("terminal-v2",self.bodies[O.C+"terminal/hourly_retained230_next.rs"])
        self.assertEqual(len(O.E229_FILES),23)
        self.assertEqual(len(O.MODIFIED),7)

    def test_full_and_strict_commands(self):
        actor=self.bodies[G.ACTOR]
        main=self.bodies[O.C+"main_retained230_next.rs"]
        for cmd in ("qualify-retained230-99698428-poh-source","check-retained230-99698428-poh-terminal",
                    "check-retained230-99698428-poh-transcript","compare-retained230-99698428-strict-overlap",
                    "check-retained230-99698428-full-overlap-completion"):
            self.assertTrue(all(cmd in item for item in (main,actor,self.bodies[O.V])),cmd)
        self.assertIn("RuntimeMaxSec=29040",self.bodies[O.H+"launch.py"])
        self.assertIn("OnSuccess=",self.bodies[O.H+"launch.py"])
        self.assertIn("OnSuccess=",actor)

    def test_donor_and_projected_source_sets(self):
        for kind,(solo,joint) in {"native":(314,317),"collector":(130,137),"fleet":(687,690)}.items():
            d=self.donors[kind]
            for joined,count in ((False,solo),(True,joint)):
                result=Q.projected(d["source_hashes"],joined)
                self.assertEqual(len(result),count)
                self.assertEqual(result,set().union(*(Q.projected(rows,joined) for rows in d[Q.NAMES[kind]].values())))
                self.assertTrue(set(O.COPIED).isdisjoint(result))
                if kind=="collector":
                    self.assertTrue(G.ROOTS<=result)
                else:
                    self.assertIn(G.ACTOR,result)
            self.rejects(Q.projected,d["source_hashes"],False,True)

    def test_foreign_depfile_or_omitted_test(self):
        for kind,d in self.donors.items():
            key=Q.NAMES[kind]
            self.rejects(Q.compare_compiled,kind,d,d,d["source_revision"],False)
            one=next(iter(d["additional_exact_tests"]))
            self.rejects(Q.exact_passed,{}, {one})
            self.rejects(Q.exact_passed,{one:"test "+one+" ... FAILED\n"},{one})
            # Exercise coverage against genuine donor maps without fabricating a future build.
            with patch.dict(Q.compare_compiled.__globals__,{"projected":lambda rows,*args:set(rows)}):
                Q.compare_compiled(kind,d,d,d["source_revision"],False)
                name=next(iter(d[key]))
                self.rejects(Q.compare_compiled,kind,d,changed(d,(key,name),{}),d["source_revision"],False)
                self.rejects(Q.compare_compiled,kind,d,changed(d,("additional_exact_tests",one),""),d["source_revision"],False)

    def test_selector_union_rejects_conflicts(self):
        selectors=read_json("control-selectors.json")
        for kind,n,ignored in (("native",5,3),("collector",4,1),("fleet",1,1)):
            tests=Q.combined([selectors,selectors],kind)
            self.assertEqual(len(tests),n)
            self.assertEqual(sum(t["ignored"] for t in tests),ignored)
            self.rejects(Q.combined,[selectors,changed(selectors,(kind,0,"ignored"),not selectors[kind][0]["ignored"])],kind)
        self.rejects(O.selector_paths,False,True)
        self.assertEqual(O.selector_paths(True,True),[O.SELECTORS,O.E229_SELECTORS,O.E264_SELECTORS])


if __name__=="__main__":
    unittest.main()
