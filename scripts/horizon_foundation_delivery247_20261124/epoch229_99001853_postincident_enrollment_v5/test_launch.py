"""No runtime, locks, fits or child processes. Mutate isolated metadata only."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import runpy
from types import FunctionType
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"launch.py"))
P=runpy.run_path(str(HERE/"preflight.py"))
S,C=P["S"],P["C"]
L=runpy.run_path(str(P["REHEARSAL"]/"lifecycle.py"))
PROFILE=json.loads((HERE/"profile-contract.json").read_bytes())
PRODUCTION=C["PRODUCTION"]
FAIL=(AssertionError,ValueError,KeyError,TypeError)
G=C["GUARDS"][PRODUCTION]
UNIT=C["UNITS"][PRODUCTION]


def untrusted_start():
    data={}
    def put(path,obj):
        data[str(path)]=deepcopy(obj)
        return A["reference"](path,A["encoded"](obj))
    def load(ref):
        body=data[ref["path"]]
        assert A["reference"](ref["path"],A["encoded"](body))==ref
        return deepcopy(body)
    proof=P["read"](A["PARENT"])
    assert put(A["PARENT"]["path"],proof)==A["PARENT"]
    old=P["read"](proof["scope"])
    previous=P["read"](proof["release"])
    step=P["read"](proof["attempt"])
    identities={k:old[k] for k in ("host_identity","trace_identity","placeholder","directories")}
    # Keep the previous test's shape, but never reuse its claimed identities.
    for m in identities["directories"].values():
        m["inode"]+=12345
    for key in ("host_identity","trace_identity","placeholder"):
        identities[key]["inode"]+=12345
    release=put(S/"release.json",dict(test_only=True))
    fit=put(S/"fit.json",dict(test_only=True))
    s,scope=L["assemble"](PRODUCTION,old["original_profile"],PROFILE["actor_hashes"],C["BOOT"],
        old["host_mount_namespace"],old["host_network_namespace"],old["floor"],fit,identities,
        put,load,1,profile=A["PROFILE"],release=release,proof=A["PARENT"])
    iid,gid="a"*32,"b"*32
    owner=dict(Id=UNIT,InvocationID=iid,MainPID="3000")
    ready=P["read"](proof["ready"])
    ready.update(invocation=iid,pid=3000,ticks=70000,scope_sha256=scope["sha256"],
                 private_network=False,network_namespace=s["host_network_namespace"])
    ready["view"]["host_identity"]=s["host_identity"]
    ready_ref=put(S/"ready-attested.json",ready)
    plan=put(S/"guard-plan.json",C["guardspec"](s,iid))
    timer=dict(Id=G.replace(".service",".timer"),ActiveState="active",Unit=G,InvocationID="c"*32)
    alias=P["read"](previous["alias"])
    alias.update(unit=G,invocation=gid,plan=plan,scope_sha256=scope["sha256"])
    alias["view"]["host_identity"]=s["host_identity"]
    sample=P["read"](previous["sample"])
    sample.update(producer_invocation_id=iid,guard_invocation_id=gid,plan=plan["path"],plan_sha256=plan["sha256"])
    sample["producer"].update(invocation_id=iid,pid=3000,cgroup="/system.slice/"+UNIT)
    held=put(S/"guard-receipts"/("sample-"+gid+".json"),sample)
    published=put(S/"startup"/iid/"guard-sample.json",sample)
    clock=dict(observed_usec=1_000_000,deadline_usec=11_000_000,reply="t 11000000",timer=timer,query=C["timer_query"](PRODUCTION))
    token=dict(previous,ready=ready,timer=timer,clock=clock,plan=plan,admission=s["admission"],
               sample=put(S/"initial-guard.json",sample),alias=put(S/"initial-alias.json",alias),
               completed_guard=dict(previous["completed_guard"],Id=G),guard_success_cursor="new")
    guard=dict(release=put(S/"guard-admission.json",token),initial_sample=held,plan=plan,
               alias=put(S/"guard-alias"/(gid+".json"),alias),guard_invocation=gid,guard_success_cursor="new")
    step.update(release=guard["release"],scope_sha256=scope["sha256"],invocation=iid,pid=3000,ticks=70000,
                argv=s["argv"],recorded_usec=2_000_000,deadline_usec=11_000_000)
    attempt_ref=put(S/"attempt-attested.json",step)
    return dict(s=s,scope=scope,owner=owner,ready_ref=ready_ref,ready=ready,attempt_ref=attempt_ref,
                attempt=step,guard=guard,token=token,published=published,timer=timer,load=load),put


class Quote(unittest.TestCase):
    def test_focused_full_price(self):
        q=dict(schema="foundation-epoch229-99001853-retained-disk-roster-v5",admission_issued=False,publication_authorized=False,
               capacity=dict(fits=True,protected_226_suffix_state="verified-closed",pending_suffix226_disk_bytes=0,
                    pending_suffix226_memory_bytes=0,candidate_disk_bytes=C["DISK"],candidate_total_memory_bytes=C["RAM"],
                    protected_existing_disk_bytes=98_000_000_000,guard_floor_bytes=67_000_000_000),
               focused_229_quote=dict(profile=A["PROFILE"],preflight=A["PREFLIGHT"],exclusive_online_cpus=PROFILE["exclusive_cpus"],
                    workspace_filesystem="ext4",kernel_filesystem_quota=False,sampled_tree_cap_bytes=C["TREE"],
                    filesystem_guard_sampling_allowance_bytes=10<<30,minimum_free_bytes=31_000_000_000+(128<<20),
                    **{k:PROFILE[k] for k in ("predecessor_terminal","predecessor_poh_drain","bootstrap_bank_witness")}))
        self.assertEqual(A["protected_floor"](q,PROFILE),q["focused_229_quote"]["minimum_free_bytes"])
        for field,value in (("candidate_total_memory_bytes",195<<30),("fits",False),("guard_floor_bytes",0),
                            ("pending_suffix226_disk_bytes",1),("candidate_disk_bytes",C["TREE"])):
            with self.assertRaises(FAIL):
                A["protected_floor"](dict(q,capacity=dict(q["capacity"],**{field:value})),PROFILE)

    def test_worker_location(self):
        tail=Path("scratch/.historical-runtime/jetstreamer-historical-parent-Ab123b/bound-worker/historical-worker")
        for root in (A["ROOT"],A["VISIBLE"]):
            self.assertEqual(A["worker_path"](root/tail),tail)
        for wrong in (Path("/tmp")/tail,A["ROOT"]/"ledger/historical-worker",A["ROOT"]/"scratch"/".." /tail,
                      A["VISIBLE"]/str(tail).replace("Ab123b","Abc"),A["ROOT"]/str(tail).replace("bound-worker","ledger")):
            with self.assertRaises(FAIL):A["worker_path"](wrong)

    def test_pid_reuse(self):
        from io import BytesIO
        class Proc:
            def __init__(self,name=None):self.name=name
            def __truediv__(self,k):return Proc(k)
            def read_text(self):
                return "0::/system.slice/"+UNIT if self.name=="cgroup" else ""
            def open(self,_):return BytesIO(b"test-only")
            def readlink(self):return Path("historical-worker")
        verify=A["checked_worker_identity"]
        for end in (222,333):
            ticks=iter([222,end])
            f=FunctionType(verify.__code__,dict(verify.__globals__,worker_start_ticks=lambda p:next(ticks)))
            if end==222:
                self.assertEqual(f(Proc(),hashlib.sha256(b"test-only").hexdigest()),222)
            else:
                with self.assertRaises(AssertionError):f(Proc(),hashlib.sha256(b"test-only").hexdigest())

    def test_partial_cleanup_respects_identities(self):
        for foreign in (False,True):
            stopped=[];written=[]
            def props(unit,keys):
                if unit==UNIT:return dict(InvocationID=("e" if foreign else "a")*32)
                if unit==G.replace(".service",".timer"):return dict(ActiveState="inactive",Job="")
                raise AssertionError(unit)
            captured=dict(unit=UNIT,invocation="a"*32,timer={"Id":G.replace(".service",".timer")})
            mock=dict(C=dict(C,record=lambda path,doc,m:written.append(doc)),
                      I=dict(closed=lambda unit:unit in stopped or unit==G,props=props,run=lambda a,b,u,timeout:stopped.append(u),
                             until=lambda f,t:self.assertTrue(f())),timer_active=lambda p:captured["timer"])
            # Simulate the pre-registration failure path entirely in memory.
            variant=A["startup_failure"]
            class Fake:
                def __truediv__(self,name):return self
                def exists(self):return False
            test=FunctionType(variant.__code__,dict(variant.__globals__,STATE=Fake()))
            if foreign:
                with self.assertRaises(AssertionError):test(mock,captured,AssertionError("fixture"))
                self.assertEqual(stopped,[])
                self.assertIn("closure_error",written[0])
            else:
                test(mock,captured,AssertionError("fixture"))
                self.assertEqual(stopped,[UNIT,captured["timer"]["Id"]])
                self.assertTrue(written[0]["guard_drained"])


@unittest.skipUnless(os.environ.get("RUN_AUTHORIZED_METADATA")=="1","named V5 receipts only")
class Receipt(unittest.TestCase):
    def test_v5_into_production(self):
        args,_=untrusted_start()
        r=A["startup_fields"](C,**args)
        self.assertEqual(r["scope"],args["scope"])
        self.assertEqual(r["timer"]["Triggers"],G)
        self.assertEqual(r["producer"]["main_pid"],3000)
        self.assertEqual(r["published_sample"]["sha256"],r["source_sample"]["sha256"])
        self.assertEqual(r["disk_layout"]["mount_namespace_inode"],args["ready"]["namespace"]["inode"])
        self.assertFalse(r["publication_authorized"])

    def test_rejection_mutations(self):
        for field,key,wrong in (("attempt","ticks",70001),("attempt","argv",[C["REJECT"]]),
            ("attempt","recorded_usec",6_000_000),("attempt","invocation","f"*32),("ready","private_network",True),
            ("ready","network_namespace",{}),("guard","guard_invocation","f"*32),("guard","plan",{}),
            ("guard","guard_success_cursor","old"),("timer","InvocationID","f"*32),("s","parent_rehearsal",C["V4_DRAIN"]),
            ("s","phase",C["REHEARSAL"]),("s","release",None),("published","sha256","f"*64)):
            with self.subTest(field=field,key=key):
                args,put=untrusted_start()
                args[field][key]=wrong
                if field in ("s","ready","attempt"):
                    name=dict(s="scope",ready="ready_ref",attempt="attempt_ref")[field]
                    args[name]=put(args[name]["path"],args[field])
                with self.assertRaises(FAIL):A["startup_fields"](C,**args)

    def test_registration(self):
        args,put=untrusted_start()
        initial=A["startup_fields"](C,**args)
        ready=args["ready"]
        iid=ready["invocation"]
        token=put(S/"tokens"/iid/"guard-admission.json",{})
        accepted=put(S/"guard-release-fit.json",{})
        admission=put(S/"focused-admission.json",{})
        proof=dict(worker=dict(parent_pid=3000,pid=4000,namespace=ready["namespace"],sha256=PROFILE["worker"]["sha256"]),
                   sample=put(S/"guard-receipts"/("sample-"+"d"*32+".json"),{}),
                   guard_invocation="d"*32,guard_success_cursor="new-worker")
        runner=dict(ActiveState="active",SubState="running",InvocationID=iid,MainPID="3000",
                    NRestarts="0",LoadState="loaded",Result="success")
        def register(actual=runner,evidence=proof):
            return A["registration"](args["s"],args["scope"],PROFILE,ready,args["guard"],token,admission,accepted,
                                     evidence,actual)
        receipt=register()
        self.assertEqual(receipt["runner_plan"],initial["scope"])
        self.assertEqual(receipt["run_root"],str(P["HOST"]))
        self.assertNotEqual(receipt["admission"],initial["cold_admission"])
        for k,v in (("NRestarts","1"),("MainPID","4000"),("InvocationID","a"*31+"b"),("SubState","exited")):
            with self.assertRaises(FAIL):register(actual=dict(runner,**{k:v}))
        for k,v in (("pid",3000),("parent_pid",3001),("namespace",{}),("sha256","a"*64)):
            with self.assertRaises(FAIL):register(evidence=dict(proof,worker=dict(proof["worker"],**{k:v})))


if __name__=="__main__":unittest.main()
