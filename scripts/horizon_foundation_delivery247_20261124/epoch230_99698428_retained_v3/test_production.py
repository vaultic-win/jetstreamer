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
            version="v3" if phase==P.NEG else "v4"
            self.assertTrue(str(P.kit(phase)).endswith("dec12-"+version))
            self.assertTrue(P.root(phase).name.endswith("fixture-"+version))
            self.rejects(R.pin,phase,"0"*64)
            self.rejects(R.pin,phase,"unverified")
        for name in (O.SEMANTICS,O.H+"disk_startup.py"):
            self.assertIn("99698428-retained-workerless-dec12-v3",self.bodies[name])
        self.assertEqual(R.ROOT,P.PRODUCTION)
        for name in (O.NATIVE,O.H+"launch.py"):
            self.assertIn(P.DENIAL["sha256"],self.bodies[name])
            self.assertIn(P.FAILED_EOF["sha256"],self.bodies[name])
            self.assertIn(P.unit(P.EOF),self.bodies[name])
            self.assertIn(str(P.root(P.EOF)/"scratch"),self.bodies[name])
            self.assertNotIn(P.V3_UNIT,self.bodies[name])
        self.rejects(O.pins,{})
        old=R.read(self.packet["profile"])
        self.rejects(O.pins,{"profile.json":self.packet["profile"],"preflight.json":self.packet["profile"],"recorded-extent.json":old["extent"]})

    def test_real_negative_and_rejected_v3_eof(self):
        ref=P.DENIAL
        self.assertEqual(R.pin(P.NEG,ref["sha256"]),ref)
        controls=P.controls(P.D.git("rev-parse","origin/account-updates").decode().strip())
        d,scope,result,release=R.stage(P.NEG,ref,None,self.old,controls)
        self.assertEqual(d["scope"],P.DENIAL_SCOPE)
        self.assertEqual(scope["source_revision"],P.V3_SOURCE)
        self.assertEqual(result["kernel_worker_execve_errno"],"EACCES")
        self.assertEqual(release["guard_sample"],d["guard"])
        for digest in (ref["sha256"],P.FAILED_EOF["sha256"]):
            self.rejects(R.pin,P.EOF,digest)
        self.rejects(R.pin,P.NEG,P.FAILED_EOF["sha256"])
        self.rejects(R.identity,P.previous_eof_failure(),P.EOF,P.DENIAL,self.candidate)
        self.rejects(R.identity,d,P.EOF,P.DENIAL,self.candidate)
        self.rejects(R.identity,changed(d,("scope","sha256"),"a"*64),P.NEG,None,self.candidate)
        self.rejects(R.identity,changed(d,("worker_started",),True),P.NEG,None,self.candidate)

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

    def test_optional_264_compiler_sources(self):
        self.assertEqual(len(O.E264_FILES),12)
        for kind,count in (("native",319),("collector",138),("fleet",692)):
            d=self.donors[kind]
            plain=Q.projected(d["source_hashes"],True)
            result=Q.projected(d["source_hashes"],True,True)
            self.assertEqual(len(result),count)
            self.assertEqual(result-plain,{O.E264_POH} if kind=="collector" else {O.E264_NATIVE,O.E264_ACTOR})
            self.assertEqual(result,set().union(*(Q.projected(rows,True,True) for rows in d[Q.NAMES[kind]].values())))
            if kind=="collector":
                self.assertIn(O.H.split("epoch230_99698428_retained_v3")[0]+"epoch264_114149276_retained/epoch-hashes.txt",plain)

    def test_optional_264_requires_workerless_v3_and_eof_v4(self):
        # Only the denial has a known digest here. The EOF digest is synthetic.
        for phase,version,pin in (("workerless","v3",O.E264_DENIAL),("worker-eof","v4","1"*64)):
            path=f"/var/lib/jetstreamer/horizon264-114149276-retained-{phase}-dec12-{version}/verified-drain.json"
            ref=dict(path=path,sha256=pin)
            O.retry_fixture(ref,phase)
            for name in set(("v1","v2","v3","v4","v5"))-{version}:
                self.rejects(O.retry_fixture,dict(ref,path=path.replace(version+"/",name+"/")),phase)
            self.rejects(O.retry_fixture,dict(ref,sha256="1"*64 if phase=="workerless" else O.E264_DENIAL),phase)
            self.rejects(O.retry_fixture,dict(ref,sha256=O.E264_FAILED_EOF),phase)
            self.rejects(O.retry_fixture,ref,"workerless" if phase=="worker-eof" else "worker-eof")
            self.rejects(O.retry_fixture,dict(ref,sha256="0"*64),phase)
            self.rejects(O.retry_fixture,dict(ref,sha256="f"*63),phase)

    def test_optional_264_dependency_rejections(self):
        entry=[O.E264_ACTOR, "mod retained264_114149276_retry;", "hourly264_114149276_retry.rs"]
        policy=O.tree_git("show",O.DONOR+":"+O.C+"terminal/hourly264_114149276.rs").decode()
        O.verify_retry_includes(*entry,policy)
        for i in range(3):
            self.rejects(O.verify_retry_includes,*changed(entry,(i,),"foreign"),policy)
        for unknown in ("epoch264_114149276_retained_retry","foreign"):
            self.rejects(O.verify_retry_includes,*entry,policy.replace("epoch264_114149276_retained",unknown))
        self.rejects(O.verify_retry_includes,*entry,policy+'\ninclude_bytes!("extra")')

    def test_optional_264_foreign_generations_and_topology(self):
        self.assertEqual(O.E264_BUDGET,530562678784)
        self.assertEqual(len(set(O.E264_CPUS)),16)
        self.assertTrue(set(O.E264_CPUS).isdisjoint(A.CPUS+A.SIBLINGS))
        # No successor fixture claims. Try both historical controls as
        # invalid E264 metadata, then mutate each permission and budget flag.
        for phase in ("workerless","worker-eof"):
            for foreign in (self.packet["profile"],P.FAILED):
                self.rejects(O.retry_fixture,foreign,phase)
        body=dict(schema="foundation-264-114149276-retry-render-v1",
            revision_before_retry=O.DONOR,control_ancestor=O.DONOR,
            source_gate_sha256=O.digest((HERE/"source_gate.py").read_bytes()),
            sampled_tree_bytes=484<<30,home_bytes=O.E264_BUDGET,exclusive_cpus=O.E264_CPUS,
            compiled_tests_run=False,producer_admitted=False,publication_authorized=False)
        paths={k:"M" for k in O.MODIFIED}|{k:"A" for k in O.E264_FILES}
        # A correct envelope reaches the required source maps. Any unreviewed
        # change must be rejected before looking up an actual source or drain.
        with self.assertRaisesRegex(KeyError,"modified"):
            O.check_retry_manifest(body,O.DONOR,paths)
        for key,value in (("home_bytes",0),("sampled_tree_bytes",576<<30),("exclusive_cpus",O.E264_CPUS[:-1]),
                          ("publication_authorized",True),("compiled_tests_run",True),("producer_admitted",True)):
            with self.assertRaises(AssertionError):
                O.check_retry_manifest(changed(body,(key,),value),O.DONOR,paths)
        for name in paths:
            with self.assertRaises(AssertionError):
                O.check_retry_manifest(body,O.DONOR,{k:v for k,v in paths.items() if k!=name})

    def test_dispatch_projections_with_and_without_retry(self):
        self.assertEqual(O.digest(O.tree_git("show",O.DONOR+":"+O.E266_ORIGINAL)),
            "ce82de7c6fc31409aa3414894ab61549461072cfc34901ae4189abfba4ca1816")
        for kind,counts in (("native",(318,320)),("collector",(137,138)),("fleet",(691,693))):
            d=self.donors[kind]
            for retry,count in zip((False,True),counts):
                paths=Q.projected(d["source_hashes"],True,retry,True)
                self.assertEqual(len(paths),count)
                self.assertEqual(paths-Q.projected(d["source_hashes"],True,retry),
                                 set() if kind=="collector" else {O.E266_ACTOR})
                union=set()
                for rows in d[Q.NAMES[kind]].values():
                    result=Q.projected(rows,True,retry,True)
                    self.assertEqual(O.E266_ACTOR in result,O.V in rows)
                    self.assertEqual(O.E266_ORIGINAL in result,O.V in rows)
                    union.update(result)
                    if O.V in rows:
                        self.rejects(Q.projected,set(rows)-{O.E266_ORIGINAL},True,retry,True)
                self.assertEqual(paths,union)
        self.rejects(Q.projected,{},False,False,True)
        self.rejects(Q.projected,{},True,False,1)

    def test_dispatch_selector_only_enrolls_one_native_test(self):
        suite=dict(native=[dict(selector=O.E266_TEST,ignored=False)],collector=[],fleet=[])
        self.assertEqual(Q.checked_suite(O.E266_SELECTORS,suite),suite)
        for kind,d in self.donors.items():
            self.assertEqual(Q.added_tests([suite],kind,d["additional_exact_tests"]),suite[kind])
        for keys,value in ((("native",0,"ignored"),True),(("native",0,"ignored"),0),
                           (("native",0,"selector"),"foreign::test"),(("native",),[]),
                           (("fleet",),suite["native"]),(("collector",),suite["native"])):
            self.rejects(Q.checked_suite,O.E266_SELECTORS,changed(suite,keys,value))
        self.rejects(Q.checked_suite,O.E266_SELECTORS,dict(suite,extra=[]))

    def test_dispatch_requires_postimage_actor_and_unchanged_worker(self):
        # Synthetic module text only. Never create an emitted revision or a successful build.
        actor=b"dispatch\n"
        suite=dict(native=[dict(selector=O.E266_TEST,ignored=False)],collector=[],fleet=[])
        selectors=json.dumps(suite).encode()
        original=O.E266_ORIGINAL
        includes=''.join('include_bytes!("../../../../../'+name+'")\n' for name in (original,O.E266_ACTOR))
        text=(includes+"#[test]\nfn "+O.E266_TEST.rsplit("::",1)[-1]+"() {}\n").encode()
        meta=dict(schema="foundation-266-115161723-joint-dispatch-v1",control_ancestor=O.DONOR,
                  modified={O.V:O.digest(text)},generated={},
                  actor=dict(path=O.E266_ACTOR,sha256=O.digest(actor)),
                  selectors=dict(path=O.E266_SELECTORS,sha256=O.digest(selectors)))
        changes={O.V:"M",O.E266_MANIFEST:"A"}
        args=(O.DONOR,changes,text,actor,selectors)
        O.check_dispatch_manifest(meta,*args)
        for keys,value in ((("actor","path"),original),(("actor","sha256"),"a"*64),
                           (("selectors","path"),O.SELECTORS),(("selectors","sha256"),"b"*64),
                           (("control_ancestor",),"0"*40),(("schema",),"other"),
                           (("modified",O.V),O.PRIOR[O.V]),(("generated",),{O.N:"e"*64})):
            self.rejects(O.check_dispatch_manifest,changed(meta,keys,value),*args)
        self.rejects(O.check_dispatch_manifest,meta,O.DONOR,changes|{original:"M"},text,actor,selectors)
        self.rejects(O.check_dispatch_manifest,meta,O.DONOR,{O.V:"M"},text,actor,selectors)
        for old,new in ((original,"foreign"),(O.E266_ACTOR,"foreign"),("#[test]","#[ignore]\n#[test]"),
                        ("#[test]","#[test]\n#[ignore]"),("include_bytes!","include_str!")):
            bad=text.replace(old.encode(),new.encode())
            self.rejects(O.check_dispatch_manifest,dict(meta,modified={O.V:O.digest(bad)}),
                         O.DONOR,changes,bad,actor,selectors)
        bad=json.dumps(changed(suite,("native",0,"ignored"),True)).encode()
        self.rejects(O.check_dispatch_manifest,changed(meta,("selectors","sha256"),O.digest(bad)),
                     O.DONOR,changes,text,actor,bad)

    def test_dispatch_and_legacy_restoration_ledger(self):
        self.rejects(O.selector_paths,False,False,True)
        self.rejects(O.selector_paths,True,True,1)
        for retry in (False,True):
            for dispatch in (False,True):
                names=O.selector_paths(True,retry,dispatch)
                self.assertEqual(names,[O.SELECTORS,O.E229_SELECTORS]+([O.E264_SELECTORS] if retry else [])+
                                 ([O.E266_SELECTORS] if dispatch else []))
                body=dict(schema="foundation-230-99698428-source-relocations-v1",
                    private_build="d"*40,epoch230_emitted="a"*40,joined_229=True,joined_264=retry,
                    epoch229_emitted="b"*40 if retry else None,joined_266=dispatch,
                    epoch266_base="c"*40 if dispatch else None,selectors=names,
                    collector_entry=O.C+"main_retained230_next.rs",production_admitted=False,
                    publication_authorized=False)
                O.check_ledger(body)
                for key,value in (("joined_266",not dispatch),("joined_264",not retry),("joined_229",False),
                                  ("selectors",names[:-1]),("production_admitted",True),
                                  ("publication_authorized",True),("collector_entry",O.C+"main.rs")):
                    self.rejects(O.check_ledger,changed(body,(key,),value))
                if dispatch:
                    for value in ("",None,body["private_build"],body["epoch229_emitted"],body["epoch230_emitted"]):
                        self.rejects(O.check_ledger,dict(body,epoch266_base=value))
        # Never let the joint revision reuse the preceding generation or skip a parent.
        self.rejects(O.check_dispatch_source,O.DONOR,O.DONOR)
        self.rejects(O.check_dispatch_source,G.BASE,O.DONOR)

    def test_required_suite_counts_and_existing_flags(self):
        suite=read_json("control-selectors.json")
        self.assertEqual(Q.checked_suite(O.SELECTORS,suite),suite)
        for kind in Q.DONORS:
            self.rejects(Q.checked_suite,O.SELECTORS,changed(suite,(kind,),suite[kind][1:]))
            self.rejects(Q.checked_suite,O.SELECTORS,changed(suite,(kind,0,"ignored"),not suite[kind][0]["ignored"]))
            self.rejects(Q.checked_suite,O.SELECTORS,changed(suite,(kind,),suite[kind]+suite[kind][:1]))
            prior=self.donors[kind]["additional_exact_tests"]
            self.assertEqual(Q.added_tests([suite],kind,prior),Q.combined([suite],kind))
            shared=next(iter(prior))
            self.assertFalse(Q.added_tests([{kind:[dict(selector=shared,ignored=False)]}],kind,prior))
            self.rejects(Q.added_tests,[{kind:[dict(selector=shared,ignored=True)]}],kind,prior)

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
