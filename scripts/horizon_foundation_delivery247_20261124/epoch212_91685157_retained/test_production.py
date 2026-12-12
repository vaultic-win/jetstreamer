"""Offline production source checks. No census, services, archive reads, or subprocesses."""
import ast, copy, hashlib, json, runpy, types, unittest
from pathlib import Path
from unittest.mock import Mock
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
N=HERE.parent/"epoch212_91685157_namespace_joint_v1014"
S=HERE.parent/"epoch212_91685157_source"
W=Path("/home/ubuntu/.jetstreamer-private/epoch212-91685157-namespace-finished-v1017-dec12-v1")
LAUNCH=runpy.run_path(str(HERE/"launch.py"))
VERIFY=runpy.run_path(str(HERE/"verify_private.py"))
SEAL=runpy.run_path(str(HERE/"seal_dispatch.py"))
PREP=runpy.run_path(str(HERE/"prepare_deployment.py"))
INSTALL=runpy.run_path(str(HERE/"prepare_verification.py"))
EXPECTED=PREP["EXPECTED_METADATA"]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(path,digest):
    raw=Path(path).read_bytes()
    assert sha(raw)==digest
    return json.loads(raw)

def read_ref(ref):
    return read(ref["path"],ref["sha256"])

def source(path, names=None):
    tree=ast.parse(path.read_text(),filename=str(path))
    if names is None: return tree
    return ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names],
                      type_ignores=[])

def module(path):
    return types.SimpleNamespace(**runpy.run_path(str(path)))

def boot():
    def document(path,uid):
        assert uid==0 and path.parent==LAUNCH["STATE"]
        digest=EXPECTED[path.name]
        return dict(path=str(path),sha256=digest),read(W/path.name,digest),None
    siblings={"epoch227_split_startup":types.SimpleNamespace(read_document=document),
              "epoch229_demotion_startup":types.SimpleNamespace(record=None),"disk_layout":None,
              "worker_exec_probe":module(HERE/"worker_exec_probe.py"),"mount_namespace":module(N/"mount_namespace.py")}
    tree=source(HERE/"disk_startup.py")
    tree.body=[n for n in tree.body if not(isinstance(n,ast.FunctionDef) and n.name=="sibling")]
    ns=dict(__name__="test",sibling=siblings.__getitem__)
    exec(compile(tree,"disk_startup.py","exec"),ns)
    return ns

class Contract(unittest.TestCase):
    def setUp(self):
        self.p=read(W/"profile.json",EXPECTED["profile.json"])
        self.f=read(W/"preflight.json",EXPECTED["preflight.json"])
        self.s=read(S/"source-prospect.json",self.p["source"]["sha256"])
        self.b=boot()
    def test_qualified_inputs(self):
        profile=self.b["execution_profile"](self.p)
        self.assertEqual(profile["file_bindings"],self.f["fixture_inputs"])
        self.assertEqual(profile["file_bindings"][:4],self.f["positive_inputs"][:4])
        self.assertEqual(profile["file_bindings"][5],self.f["positive_inputs"][5])
        self.assertNotEqual(profile["file_bindings"][4]["inode"],self.f["positive_inputs"][4]["inode"])
        self.assertEqual(profile["file_bindings"][4]["path"],self.p["checkpoint_names"]["path"])
        self.assertIn("--epoch-hashes="+profile["file_bindings"][4]["destination"],self.p["argv"])
        self.assertEqual(profile["file_bindings"][-1]["mode"],0o555)
        self.assertEqual(profile["worker_execution_route"]["probe_protocol_frames"],0)
        for i in range(6):
            bad=copy.deepcopy(profile["file_bindings"])
            bad[i]["destination"]=bad[(i+1)%6]["destination"]
            with self.assertRaises(AssertionError):
                self.b["mount_namespace"].validate_bindings(bad,self.p["run_root"])
    def test_scope_rejects_drift(self):
        self.assertEqual(sha((HERE/"disk_startup.py").read_bytes()),LAUNCH["STARTUP"]["sha256"])
        plan=LAUNCH["runner_plan"](self.p,10)
        self.b["scope"](plan)
        for k in ("unit","argv","node_sha256","profile","guard","run_root","release_root","maximum_root_physical_bytes","minimum_free_bytes"):
            with self.assertRaises(AssertionError,msg=k): self.b["scope"](dict(plan,**{k:0}))
    def test_stale_probe_process_cannot_be_accepted(self):
        directory=LAUNCH["ROOT"]/"scratch/worker-execution-proof/bound-worker/historical-worker"
        binary=Mock()
        binary.readlink.return_value=directory
        proc=Mock()
        proc.__truediv__=Mock(side_effect=lambda name:binary)
        method=LAUNCH["checked_worker_identity"]
        original=method.__globals__["worker_start_ticks"]
        try:
            method.__globals__["worker_start_ticks"]=lambda _:123
            with self.assertRaises(AssertionError):method(proc,self.p["worker"]["sha256"],24)
            binary.open.assert_not_called()
        finally:
            method.__globals__["worker_start_ticks"]=original
    def test_release_order(self):
        start=ast.unparse(source(HERE/"launch.py",["start"]))
        run=ast.unparse(source(HERE/"disk_startup.py",["run"]))
        for text,ordered in [
            (start,["--bootstrap","--validate-plan-only","--on-active=150ms","['issue']","validate_receipt","verify_copy","worker-execution-approved.json","exact_worker","cadence-registration.json"]),
            (run,["dropped_mount_proof","startup-ready.json","matches(","worker_exec_probe.execute","worker-execution-approved.json","os.execv("])]:
            indices=[text.index(m) for m in ordered]
            self.assertEqual(sorted(indices),indices)
    def test_raw_prefix_and_finalized_membership(self):
        def slots(folder,count):
            bits=(folder/"finalized.bits").read_bytes()
            self.assertEqual(len(bits),(count+7)//8)
            return [91635542+i for i in range(count) if bits[i//8]&(1<<(i%8))]
        new=slots(S,49616)
        old=slots(HERE.parent/"epoch212_91677935_source",42394)
        self.assertEqual((len(old),len(new)),(37000,43300))
        self.assertEqual(new[:37000],old)
        self.assertEqual(new[36999:37001],[91677935,91677936])
        self.assertEqual(new[-2:],[91685155,91685157])
        self.assertEqual(self.p["checkpoint_obligations"],self.s["obligations"])
        self.assertEqual([len(v) for v in self.s["obligations"].values()],[10]*7)
        self.assertEqual(self.s["actual_91677935_checkpoint"],self.p["verified_overlap"]["checkpoint"])
        self.assertEqual(sha((S/"epoch-hashes.txt").read_bytes()),self.p["checkpoint_names"]["sha256"])
    def test_previous_actual_producer_and_guard(self):
        r=self.p["verified_overlap"]
        t=read_ref(r["terminal"])
        calls=Mock()
        LAUNCH["predecessor_guard"]({"drained":calls},t)
        calls.assert_called_once()
        self.assertEqual(t["private_output"]["archive"],r["archive"])
        for key in ("Id","InvocationID","MainPID","ActiveState","Result","ExecMainStatus"):
            altered=copy.deepcopy(t); altered["guard"][key]="other"
            with self.assertRaises(AssertionError):LAUNCH["predecessor_guard"]({"drained":calls},altered)
    def test_prior_receipt_identity(self):
        r=self.p["verified_overlap"]
        full,done,drain,strict=[read_ref(r[k]) for k in ("full_poh","completion","drain","prior_strict_overlap")]
        self.assertEqual(done["strict_overlap"],r["prior_strict_overlap"])
        self.assertEqual(done["full_poh"],r["full_poh"])
        self.assertEqual(drain["completion"],r["completion"])
        self.assertEqual(strict["successor_archive"],r["archive"])
        self.assertEqual(strict["raw_write_end_exclusive"],92103290853)
        self.assertEqual(r["raw_write_end_exclusive"],92118811955)
        self.assertEqual(full["verifier_invocation"],drain["verifier_invocation"])
        self.assertEqual({k:v for k,v in full.items() if k!="schema"},{k:done[k] for k in full if k!="schema"})
    def test_actual_namespace_drains(self):
        for phase,key in [("workerless","exact_disk_namespace_fixture"),("worker-eof","copied_worker_fixture")]:
            d=read_ref(self.p[key])
            self.assertEqual(d["phase"],phase)
            self.assertTrue(d["producer_drained"] and d["guard_drained"] and d["scratch_drained"])
            self.assertEqual(d["parent_confirmation"],self.p["parent_confirmation"])
            self.assertEqual(d["mount_helper"]["sha256"],sha((N/"mount_namespace.py").read_bytes()))
            self.assertFalse(d["replay_admitted"] or d["publication_authorized"])
        self.assertEqual(d["negative"],self.p["exact_disk_namespace_fixture"])
        self.assertEqual(d["retained_worker_copy"]["sha256"],self.p["worker"]["sha256"])
    def test_actual_parent(self):
        c=read(W/"compiled-source.json",EXPECTED["compiled-source.json"])["parent"]
        confirmation=read_ref(self.p["parent_confirmation"])
        drain=read_ref(self.p["parent_verified_drain"])
        self.assertEqual(confirmation["parent"],drain["parent"])
        self.assertEqual(confirmation["verified_drain"],self.p["parent_verified_drain"])
        self.assertEqual(confirmation["parent"]["sha256"],self.p["node"]["sha256"])
        for k,e in [("source_revision","revision"),("source_manifest","manifest"),("worker_binding","worker_binding"),
            ("invocation","compiler_invocation"),("pid1_success_cursor","compiler_cursor"),("test_transcripts","test_transcripts")]:
            self.assertEqual(drain[k],c[e],k)
        self.assertTrue(drain["tests_passed"] and drain["cgroup_drained"] and drain["mount_drained"])
    def test_alias_ledger_and_rejection(self):
        rows=json.loads((HERE/"aliases.json").read_bytes())["paths"]
        self.assertEqual(rows,LAUNCH["SOURCE_ALIASES"])
        self.assertEqual(rows,VERIFY["SOURCE_ALIASES"])
        self.assertEqual(len(rows),8)
        lookup={}
        for path,row in rows.items():
            for name,field in [("compiled_copy","compiled_sha256"),("donor_copy","donor_sha256")]:
                self.assertEqual(sha((ROOT/row[name]).read_bytes()),row[field])
            self.assertIn(sha((ROOT/path).read_bytes()),(row["compiled_sha256"],row["original_sha256"]))
            lookup[("built",path)]=b"compiled"; lookup[("tip",path)]=b"base"
            lookup[("tip",row["donor_copy"])]=b"donor"
            lookup[("tip",row["compiled_copy"])]=b"compiled"
        method=LAUNCH["check_sources"]
        actual=method.__globals__["SOURCE_ALIASES"]
        try:
            row=next(iter(rows.values()))
            path=next(iter(rows))
            model=dict(row,original_sha256=sha(b"base"),compiled_sha256=sha(b"compiled"),donor_sha256=sha(b"donor"))
            method.__globals__["SOURCE_ALIASES"]={path:model}
            rev="a"*40
            def git(action,*args):
                if action=="merge-base":return b""
                tree,name=args[0].split(":",1)
                return lookup["built" if tree==rev else tree,name]
            build=dict(source_revision=rev,source_hashes={path:sha(b"compiled")})
            method(git,build,"tip")
            for k in [("built",path),("tip",path),("tip",row["compiled_copy"]),("tip",row["donor_copy"])]:
                keep=lookup[k];lookup[k]=b"drift"
                with self.assertRaises(AssertionError):method(git,build,"tip")
                lookup[k]=keep
        finally:method.__globals__["SOURCE_ALIASES"]=actual
    def test_selectors_preserve_ignored_fixture_tests(self):
        rows=json.loads((HERE/"selectors.json").read_bytes())
        for role,n in (("native",3),("collector",9),("fleet",2)):
            key="roster" if role=="native" else role
            self.assertEqual(len(rows[role]),n)
            self.assertEqual(tuple(x["name"] for x in rows[role]),SEAL["REQUIRED_TESTS"][key])
            self.assertTrue(any(x["ignored"] for x in rows[role]))
            with self.assertRaises(AssertionError):
                SEAL["require_tests"](key,{"tests":["test "+x["name"]+" ... ok" for x in rows[role] if not x["ignored"]]})
    def test_no_mount_scope_or_cpu_drift(self):
        self.assertEqual(set(self.p["exclusive_cpus"]),LAUNCH["PHYSICAL"])
        self.assertEqual(self.p["placement_home_bytes"],182670327808)
        self.assertEqual((self.p["cpu_selection"]["producer"],self.p["guard_cpu"],self.p["terminal_cpu"]),([20,21,22,23],24,25))
        units=INSTALL["render"]("c"*64)
        self.assertEqual(set(units),{VERIFY["DISPATCH"],VERIFY["COLLECTION"]})
        for body in units.values():
            self.assertIn("AllowedCPUs=25",body)
            self.assertIn("MemorySwapMax=0",body)
        runtime,assets=PREP["deployment_rows"](W,lambda x:x)
        self.assertEqual({str(path) for _,path,_ in assets+runtime if path.is_relative_to(ROOT)},
            {str(HERE.parent/k) for k in LAUNCH["installed_sources"]()})
        self.assertFalse(set(LAUNCH["PHYSICAL"])&{*range(16,20),26,27,*range(28,36),*range(48,52)})

if __name__=="__main__": unittest.main()
