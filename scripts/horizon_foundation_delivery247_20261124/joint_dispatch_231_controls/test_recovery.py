"""Offline checks only. The real rehearsal fixtures are the failed V1 and V2 receipts."""
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"review.py"))
P=R["recovery_reader"]()
Q=R["frozen_preflight"]()
ROOT=P["PHYSICAL"]
OLD=P["LOGICAL"]
IID="1234"*8
def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def closure_record():
    held=dict(Id=P["UNIT"],LoadState="loaded",InvocationID=IID,ActiveState="active",SubState="exited",Result="success",
        MainPID="0",ControlPID="0",Job="",ExecMainPID="311",ExecMainCode="1",ExecMainStatus="2",NRestarts="0")
    timer=dict(Id=P["GUARD"].removesuffix(".service")+".timer",ActiveState="active",Unit=P["GUARD"],InvocationID="c"*32)
    return dict(deadline_satisfied=True,guard_cadence_usec=10_000_000,final_stop_margin_usec=2_000_000,
        producer_drained_monotonic_usec=222,protection_retired_monotonic_usec=333,actual_guard_deadline_usec=10_000_444,final_stop_started_monotonic_usec=200,
        pre_stop_timer=dict(timer,typed_deadline_reply="t 10000444",next_elapse_monotonic_usec=10_000_444,observed_monotonic_usec=196),
        rows={"consumers":[],"matching_mounts":[],"namespace_pids":[],"namespace_handles":[]},
        retained_terminal=held,armed_at_producer_drain=timer)

def mock_view():
    data={}
    def record(path,value):
        raw=json.dumps(value,sort_keys=True).encode()
        data[str(path)]=raw
        return dict(path=str(path),sha256=digest(raw))
    def mapped(name,value):
        return P["logical"](record(ROOT/name,value))
    mirrors=[]
    checked=[]
    for i,origin in enumerate(P["ORIGINALS"]):
        target=origin["path"]
        first=dict(device=5,inode=100+i,size=680,mtime_ns=700,ctime_ns=710,uid=0,gid=0,mode=0o400)
        second=dict(first,inode=180+i,gid=1000,mode=0o440)
        mirror=dict(path=str(ROOT/"private-metadata-mirrors"/Path(target).name),sha256=origin["sha256"])
        mirrors.append(dict(original=origin,original_identity=first,mirror=mirror,mirror_identity=second,destination=target))
        checked.append(dict(destination=target,identity=second,sha256=origin["sha256"],
                            mount=dict(target=target,flags=["ro","nosuid","nodev","noexec"],optional=[])))
    bind=dict(path="image",sha256="b"*64)
    admission=mapped("admitted/admission.json",{"admitted":True})
    node=mapped("admitted/node_plan.json",dict(admission=admission))
    mapped("guard-proof-readable/plan.json",dict(iid=IID))
    mapped("guard-proof-readable/sample.json",dict(trip_reason=None))
    token=mapped("tokens/"+IID+"/guard-admission.json",dict(admission=admission,next_guard_monotonic_usec=10_000_444,
       guard_timer=dict(closure_record()["pre_stop_timer"],observed_monotonic_usec=150)))
    views=[dict(destination=f"/fixture/{i}") for i in range(20)]
    scope=mapped("admitted/startup.json",dict(production_profile=Q["C"]["PROFILE"],node_plan=node,metadata_mirrors=mirrors,
                 properties=dict(MountFlags="private"),profile=dict(file_bindings=views),
                 publication_authorized=False,replay_admitted=False,admission=admission,node_exec_binding=bind))
    proof=mapped("bootstrap-proof/"+IID+".json",dict(invocation=IID,scope_sha256=scope["sha256"],guarded_token=token,
                 node_exec_binding=bind,root_propagation_private=True,
                 after=[dict(target=row["destination"],flags=["ro","nosuid","nodev","noexec"],optional=[]) for row in views]))
    rows=[]
    for name in P["names"](IID):
        origin=str(ROOT/name)
        physical=dict(path=origin,sha256=digest(data[origin]))
        rows.append(dict(physical=physical,logical=P["logical"](physical)))
    owner=dict(invocation_id=IID,pid=311,private_mount_namespace=dict(device=44,inode=77))
    attempt=record(ROOT/"stdout",owner)
    mount=record(ROOT/"projection-mount-observation.json",dict(schema="foundation-231-actor-metadata-mount-observation-v3",
        **owner,original_host_paths_unchanged=True,publication_authorized=False,files=checked))
    projection=dict(schema="foundation-231-actor-metadata-projection-v3",logical_root=str(OLD),physical_root=str(ROOT),
                    prior_failed_attempt=P["FAILED"],invocation_id=IID,originals_unchanged=True,files=rows,mirrors=mirrors,
                    mount_observation=mount,guard_closure=record(ROOT/"physical-closure.json",closure_record()))
    body=dict(metadata_projection=projection,invocation_id=IID,prior_failed_attempt=P["FAILED"],admission=admission,
              scope=scope,execution_evidence=dict(scope=scope,attempt=attempt),bootstrap_proof=proof,guarded_token=token,node_exec_binding=bind)
    return data,body,record

class TestRecovery(unittest.TestCase):
    def validate(self,mutate=lambda doc:None,change=lambda data:None):
        data,body,record=mock_view()
        mutate(body)
        reference=record(ROOT/"accepted-actor.json",body)
        change(data)
        self.accessed=set()
        def checked(link,binary=False):
            if link==P["FAILED"]:
                return Q["read"](link,binary=binary)
            path=link["path"]
            assert Path(path).is_relative_to(ROOT)
            raw=data[path]
            assert digest(raw)==link["sha256"]
            self.accessed.add(path)
            return raw if binary else json.loads(raw)
        return R["mapped_input"](Q,P,reference,checked)
    def test_positive(self):
        body,read=self.validate()
        self.assertEqual(read(body["scope"])["admission"],body["admission"])
        self.assertEqual(read(body["bootstrap_proof"])["node_exec_binding"],body["node_exec_binding"])
        self.assertEqual(len(self.accessed),11)
    def test_unknown_or_wrong_reference(self):
        body,read=self.validate()
        with self.assertRaises(AssertionError):read(dict(body["scope"],sha256="d"*64))
        with self.assertRaises(KeyError):read(dict(body["scope"],path=str(OLD/"other.json")))
    def test_all_rows_bound(self):
        for i in range(7):
            with self.subTest(i=i),self.assertRaises(AssertionError):
                self.validate(lambda x:x["metadata_projection"]["files"][i]["logical"].update(sha256="a"*64))
            with self.subTest(i=i),self.assertRaises(AssertionError):
                self.validate(lambda x:x["metadata_projection"]["files"][i]["physical"].update(path=str(OLD/"other")))
            with self.subTest(i=i),self.assertRaises(AssertionError):
                self.validate(change=lambda data:data.update({str(ROOT/P["names"](IID)[i]):b"{}"}))
    def test_identity_and_authority(self):
        for bad in (lambda doc:doc.update(invocation_id=P["FAILED_IID"]),
                    lambda doc:doc.update(scope=doc["guarded_token"]),
                    lambda doc:doc.update(guarded_token=doc["bootstrap_proof"]),
                    lambda doc:doc.update(node_exec_binding={}),
                    lambda doc:doc["metadata_projection"].update(physical_root=str(OLD)),
                    lambda doc:doc["metadata_projection"].update(originals_unchanged=False),
                    lambda doc:doc["metadata_projection"]["files"].pop(),
                    lambda doc:doc["metadata_projection"]["mirrors"][0]["mirror_identity"].update(mode=0o644)):
            with self.assertRaises(AssertionError):self.validate(bad)
    def test_exact_seed_operator_change(self):
        before=R["E227_PARENT"]
        after=R["E227_SEED"]
        changed=R["delta"](before,after)
        a=R["blobs"](R["TREE"],before,changed)
        b=R["blobs"](R["TREE"],after,changed)
        self.assertEqual(R["seed_successor"](a,a,b,{},a,{}),b)
        for invalid in (a,{**b,"extra":"f"*64},dict(list(b.items())[:-1])):
            with self.assertRaises(AssertionError):R["seed_successor"](a,a,invalid,{},a,{})
        with self.assertRaises(AssertionError):R["seed_successor"](a,a,b,a,a,{})
        with self.assertRaises(AssertionError):R["seed_successor"](a,a,b,{},a,a)
    def test_prior_attempts_preserved(self):
        first,second=map(Q["read"],(R["V1_REFUSAL"],R["V2_REFUSAL"]))
        R["refusals"](second,first)
        for change in (dict(startup_accepted=True),dict(physically_drained=False),
                       dict(guard_after_producer_exit=False),dict(original_failure=R["V2_REFUSAL"]),
                       dict(invocation_id=R["V1_INVOCATION"]),dict(failed_guard=second["first_guard"])):
            with self.subTest(change=change),self.assertRaises(AssertionError):R["refusals"](dict(second,**change),first)
        with self.assertRaises(AssertionError):R["refusals"](second,dict(first,publication_authorized=True))

    def test_fresh_identity_and_guard_set(self):
        a=dict(prior_failed_attempt=R["V2_REFUSAL"],invocation_id=IID)
        R["actual_third"](a,["c"*32])
        for ident in (R["V1_INVOCATION"],R["V2_INVOCATION"]):
            with self.assertRaises(AssertionError):R["actual_third"](dict(a,invocation_id=ident),["c"*32])
        for ids in ([],["c"*32,"c"*32],["c"*32,*R["PRIOR_GUARDS"]]):
            with self.assertRaises(AssertionError):R["actual_third"](a,ids)
        with self.assertRaises(AssertionError):R["actual_third"](dict(a,prior_failed_attempt=R["V1_REFUSAL"]),["c"*32])

    def test_exact_second_seed_change(self):
        before=R["E227_SEED"];after=R["E227_V3"]
        changed=R["delta"](before,after)
        a=R["blobs"](R["TREE"],before,changed)
        b=R["blobs"](R["TREE"],after,changed)
        self.assertEqual(R["seed_revision3"](a,a,b,{},a,{}),b)
        for invalid in (a,{**b,"extra":"f"*64},dict(list(b.items())[:-1])):
            with self.assertRaises(AssertionError):R["seed_revision3"](a,a,invalid,{},a,{})
        with self.assertRaises(AssertionError):R["seed_revision3"](a,a,b,{},a,a)
        with self.assertRaises(AssertionError):R["seed_revision3"](b,a,b,{},a,{})

    def test_v3_independent_guard_qualification(self):
        import copy
        closure=closure_record()
        terminal=closure["retained_terminal"].copy()
        sample=dict(guard_invocation_id="b"*32,producer_invocation_id=IID,producer=dict(pid=311))
        drain=dict(closure=copy.deepcopy(closure),producer_invocation_id=IID,producer_unit=P["UNIT"],guard_unit=P["GUARD"],
            journal_guard_invocations=["b"*32])
        token=dict(invocation_id=IID,unit=P["UNIT"],guard_timer=dict(closure["armed_at_producer_drain"],
            next_elapse_monotonic_usec=10_000_444,typed_deadline_reply="t 10000444",observed_monotonic_usec=150),next_guard_monotonic_usec=10_000_444,
            completed_guard=dict(Id=P["GUARD"],InvocationID="b"*32))
        actor=dict(UNIT=P["UNIT"],INVOCATION_ID=IID,_UID="0",_PID="1",_BOOT_ID="e"*32,MESSAGE="Deactivated successfully.")
        event=dict(actor,UNIT=P["GUARD"],INVOCATION_ID="b"*32)
        journal=[dict(event,INVOCATION_ID=i) for i in sorted(R["PRIOR_GUARDS"]|{"b"*32})]
        args=(closure,terminal,drain,token,sample,journal,actor,event)
        R["confirmed_closure"](*args)
        for change in (lambda a:a[0].update(deadline_satisfied=False),lambda a:a[1].update(ExecMainPID="312"),
                       lambda a:a[2].update(closure={}),lambda a:a[3]["guard_timer"].update(InvocationID="a"*32),
                       lambda a:a[3].update(next_guard_monotonic_usec=4444),
                       lambda a:a[3]["guard_timer"].update(typed_deadline_reply="x 444"),
                       lambda a:a[4]["producer"].update(pid=0),lambda a:a[5].pop(),lambda a:a[6].update(_PID="31"),
                       lambda a:a[7].update(UNIT=P["UNIT"])):
            altered=copy.deepcopy(args)
            change(altered)
            with self.subTest(change=change),self.assertRaises(AssertionError):R["confirmed_closure"](*altered)

    def test_v3_real_timer_bound(self):
        for change in (dict(actual_guard_deadline_usec=333),dict(protection_retired_monotonic_usec=10_000_444),
                       dict(deadline_satisfied=False),dict(final_stop_margin_usec=0),dict(rows={"consumers":[311]})):
            with self.subTest(change=change),self.assertRaises(AssertionError):
                P["closure_policy"](dict(closure_record(),**change),IID,311)

    def test_operator_bytes(self):
        self.assertEqual(runpy.run_path(str(HERE/"stage_preflight.py"))["REVIEW_SHA"],digest((HERE/"review.py").read_bytes()))
        self.assertEqual(R["RECOVERY_READER"],digest((HERE/"recovery_reader.py").read_bytes()))
        self.assertEqual(Q["read"](P["FAILED"])["invocation_id"],P["FAILED_IID"])

if __name__=="__main__":unittest.main()
