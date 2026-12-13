"""Synthetic regression tests. No host, payload, admission or service queries."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"lifecycle256.py"))
PIN=M["pin"]
LANES=M["LANES"]


def fixture(e,phase):
    p=LANES[e]
    def ref(path):
        return PIN(path,sha256(str(path).encode()).hexdigest())
    reg=ref(p["state"]/"cadence-registration.json")
    watched=ref(p["state"]/"terminal-watcher.json")
    producer,wid,did,vid,cid=(s*32 for s in "12345")
    live=dict(invocation=producer,watcher_manager=dict(InvocationID=wid),pid=58,registration=reg,watcher=watched)
    data={}
    def put(path,body):
        data[str(path)]=body
        return ref(path)
    def read(row):
        assert row==ref(row["path"])
        return data[row["path"]]
    def exists(path):
        return str(path) in data
    def owner(unit,iid,cpus,ram):
        return dict(Id=unit,InvocationID=iid,ActiveState="active",MainPID="12345",
                    ControlGroup="/system.slice/"+unit,AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax="0")
    def retired(unit,iid):
        return dict(Id=unit,InvocationID=iid,ActiveState="inactive",ControlPID="0",Job="",MainPID="0",
                    ControlGroup="",Result="success",ExecMainStatus="0")
    def journal(unit,iid):
        expected={p["dispatch"]:did,p["worker"]:vid,p["collect"]:cid}
        assert iid==expected[unit] or (iid is None and unit==p["collect"])
        return dict(iid=expected[unit],cursor="s="+unit,monotonic=int(expected[unit][0]))
    def success(unit,iid,cursor,boot):
        assert boot==M["BOOT"] and cursor=="s="+unit
        assert iid=={p["producer"]:producer,p["watcher"]:wid,p["dispatch"]:did,p["worker"]:vid,p["collect"]:cid}[unit]
    root=p["verify"]
    actor=ref(root/"verify-private.py")
    old=put(root/"dispatch-scope.json",dict(actor=actor,reader=M["READER"]))
    worker_collector=ref(root/"original-collector.json")
    dispatcher=ref(p["overlay"]/"verify-private.py")
    current=put(p["overlay"]/"dispatch-scope.json",
                dict(worker_actor=actor,worker_scope=old,actor=dispatcher,fleet=M["BUILDS"]["fleet"],
                     native=M["BUILDS"]["native"],roster_release=M["RELEASE"],worker_collector=worker_collector))
    proof=dict(additive_references=dict(scope=current,worker_scope=old,registration=reg,watcher=watched,
                                       worker_collector=worker_collector))
    def load():
        return M["lifecycle"](e,live,proof,read,ref,success,exists=exists,journal=journal)
    if phase=="replay":
        return load,live,proof,data,read
    closed=retired(p["producer"],producer)
    exit_doc=put(p["state"]/"exit/pid1-exit.json",dict(
        schema=p["schema"]+"-retained-disk-pid1-exit-v1",boot_id=M["BOOT"],launch=reg,
        producer_pid=live["pid"],producer_invocation=producer,properties=closed))
    out=dict(native_manifest_complete_verified=True,independent_full_poh_verified=False,
             terminal_checkpoint=dict(slot=p["end"],slot_complete=True,last_blockhash=p["last"],accounts_hash=p["accounts"]))
    for k in ("archive","manifest"):
        out[k]=dict(ref(root/k),identity=dict(bytes=10))
    receipt=put(p["state"]/"terminal.json",dict(
        schema=p["schema"]+"-retained-disk-terminal-v1",unit=p["producer"],epoch=int(e),producer_pid=live["pid"],
        launch=reg,boot_id=M["BOOT"],producer_drained=True,guard_drained=True,publication_authorized=False,
        invocation_id=producer,pid1_exit=exit_doc,producer=closed,guard=retired(p["guard"]+".service",""),
        timer=dict(Id=p["guard"]+".timer",ActiveState="inactive",Job="",InvocationID=""),
        first_slot=p["first"],first_recorded_slot=p["first"],bootstrap_slot=p["first"]-1,last_slot=p["end"],
        recorded_positions=p["positions"],state="checkpoint-verified",failure=None,private_output=out,
        manager_events=[dict(UNIT=p["producer"],INVOCATION_ID=producer,_BOOT_ID=M["BOOT"],_PID="1",_UID="0",
          __CURSOR="s="+p["producer"],MESSAGE_ID="7ad2d189f7e94e70a38c781354912448")]))
    closure=dict(terminal=receipt,registration=reg,watcher=watched,
                 pid1_success={u:"s="+u for u in (p["producer"],p["watcher"])})
    dispatch=put(p["overlay"]/("dispatch-"+did+".json"),dict(actor=dispatcher,scope=current,closure=closure,
        owner=owner(p["dispatch"],did,p["admin"],1<<30),publication_authorized=False))
    booked=put(root/"admission.json",dict(actor=actor,scope=old,joint_scope=current,dispatch=dispatch,
        terminal=receipt,verifier=M["READER"],closure=closure,publication_authorized=False,fit=dict(
            cpus=p["cpus"][:],siblings=[x+64 for x in p["cpus"]],memory_bytes=5<<30,evidence_bytes=64<<20,
            worker_collector=worker_collector,verification_roster=M["BUILDS"]["native"],fleet=M["BUILDS"]["fleet"],
            roster_release=M["RELEASE"],margins=dict(disk=1,hard_ram=2,available_ram=3))))
    launch=put(root/"launch.json",dict(owner=owner(p["worker"],vid,"-".join(map(str,p["cpus"])),5<<30),
                                      admission=booked,terminal=receipt))
    if phase=="verifier":
        return load,live,proof,data,read
    full=put(root/"poh-completion.json",dict(schema=p["schema"]+"-independent-private-poh-v1",reader=M["READER"],
        launch=launch,terminal=receipt,producer_invocation=producer,verifier_invocation=vid,archive=out["archive"],
        manifest=out["manifest"],full_poh_verified=True,publication_authorized=False,positions=p["positions"],
        blocks=p["blocks"],skipped_slots=p["skips"],stdout=ref(root/(vid+".stdout")),stderr=ref(root/(vid+".stderr"))))
    overlap=put(root/"strict-overlap.json",dict(schema=p["schema"]+"-strict-retained-overlap-v1",
        epoch=int(e),successor=receipt,successor_invocation=producer,successor_archive=out["archive"],successor_full_poh=full,
        first_slot=p["first"],last_slot=p["overlap_end"],positions=p["overlap"][0],blocks=p["overlap"][1],
        skipped_slots=p["overlap"][2],raw_write_start=p["raw"][0],raw_write_end_exclusive=p["raw"][1],
        predecessor=dict(sha256=p["predecessor"][0]),predecessor_full_poh=dict(sha256=p["predecessor"][1]),
        predecessor_verified_drain=dict(sha256=p["predecessor"][2]),strict_overlap_accepted=True,
        normalized_sha256="8"*64,publication_authorized=False))
    verified=put(root/"completion.json",dict(read(full),schema=p["schema"]+"-independent-private-full-and-overlap-v1",
        full_poh=full,strict_overlap=overlap,strict_overlap_verified=True,overlap_positions=p["overlap"][0]))
    put(root/"verified-drain.json",dict(completion=verified,launch=launch,pid1_success_cursor="s="+p["worker"],
        verifier_invocation=vid,guarded_producer_closed=True,publication_authorized=False))
    return load,live,proof,data,read


class Lifecycle(unittest.TestCase):
    def reject(self,func,*args):
        with self.assertRaises((AssertionError,TypeError,KeyError,ValueError)):
            func(*args)

    def test_replay_verifier_and_verified(self):
        for e in LANES:
            for phase in ("replay","verifier","verified"):
                load,live,proof,_,read=fixture(e,phase)
                row=load()
                self.assertEqual(row["phase"],phase)
                M["checked_state"](e,live,proof,row,read)

    def test_wrong_owner_source_or_resource(self):
        for e,p in LANES.items():
            for file,path,wrong in (
                ("admission.json","fit/roster_release",M["K"]["RELEASE"]),
                ("admission.json","fit/fleet",M["K"]["BUILDS"]["fleet"]),
                ("admission.json","fit/verification_roster",M["K"]["BUILDS"]["native"]),
                ("admission.json","fit/worker_collector",None),
                ("admission.json","fit/memory_bytes",4<<30),("admission.json","fit/evidence_bytes",0),
                ("admission.json","fit/siblings",[0,1]),("admission.json","fit/margins/disk",-1),
                ("admission.json","actor",None),("admission.json","joint_scope",None),
                ("admission.json","verifier",None),("launch.json","owner/MemorySwapMax","1"),
                ("launch.json","owner/AllowedCPUs","4-5"),("launch.json","owner/InvocationID","0"*32)):
                load,_,_,data,_=fixture(e,"verifier")
                o=data[str(p["verify"]/file)]
                parts=path.split("/")
                for k in parts[:-1]:
                    o=o[k]
                o[parts[-1]]=wrong
                self.reject(load)

    def test_partial_or_invalid_terminal(self):
        for e,p in LANES.items():
            for key,val in (("producer_drained",False),("guard_drained",False),("state","failed-needs-repair"),
                            ("invocation_id","a"*32),("boot_id","b"*32),("recorded_positions",0),
                            ("pid1_exit",None),("publication_authorized",True),("manager_events",[])):
                load,_,_,data,_=fixture(e,"verifier")
                data[str(p["state"]/"terminal.json")][key]=val
                self.reject(load)
            load,_,_,data,_=fixture(e,"verifier")
            del data[str(p["verify"]/"launch.json")]
            self.reject(load)
            load,_,_,data,_=fixture(e,"verified")
            del data[str(p["verify"]/"verified-drain.json")]
            self.reject(load)

    def test_completion_mutations(self):
        for e,p in LANES.items():
            for file,key,val in (
                ("poh-completion","verifier_invocation","a"*32),("poh-completion","full_poh_verified",False),
                ("strict-overlap","strict_overlap_accepted",False),("strict-overlap","raw_write_start",42),
                ("strict-overlap","successor_full_poh",None),("strict-overlap","positions",5),
                ("strict-overlap","predecessor_verified_drain",None),("strict-overlap","normalized_sha256",""),
                ("completion","strict_overlap_verified",False),("verified-drain","pid1_success_cursor","s=unused"),
                ("verified-drain","guarded_producer_closed",False)):
                load,_,_,data,_=fixture(e,"verified")
                data[str(p["verify"]/(file+".json"))][key]=val
                self.reject(load)

    def test_exact_verifier_pricing_and_closure(self):
        # The original E264 closure gate is independent. No external metadata
        # is needed for this isolated recheck of the two new owner branches.
        original=M["K"]["verification264"]
        self.addCleanup(M["K"].__setitem__,"verification264",original)
        M["K"]["verification264"]=lambda read:M["CLOSURE264"]
        for first,second in (("verifier","verified"),("verified","verifier"),("verified","verified"),("verifier","verifier")):
            census=dict(owners={},periodic_guards={},verification_handoffs={},capacity=dict(verification_handoff_disk_bytes=0))
            pair=dict(peer_states={})
            for e,phase in zip(LANES,(first,second),strict=True):
                p=LANES[e]
                load,live,_,_,_=fixture(e,phase)
                pair["active"+e]=live
                row=pair["peer_states"][e]=load()
                if phase=="verifier":
                    census["owners"][p["worker"]]=dict(systemd=row["owner"],process_start_ticks=100,memory_current_bytes=8)
                    census["verification_handoffs"][p["worker"]]=row["admission"]
                    census["capacity"]["verification_handoff_disk_bytes"]+=64<<20
            before=deepcopy(census)
            M["charged_peers"](census,pair,None)
            self.assertEqual(census,before)
            altered=deepcopy(census)
            altered["capacity"]["verification_handoff_disk_bytes"]+=1
            self.reject(M["charged_peers"],altered,pair,None)
            for e,p in LANES.items():
                altered=deepcopy(census)
                altered["owners"][p["producer"]]={}
                self.reject(M["charged_peers"],altered,pair,None)
                altered=deepcopy(census)
                if pair["peer_states"][e]["phase"]=="verifier":
                    altered["verification_handoffs"][p["worker"]]=pair["peer_states"][e]["launch"]
                else:
                    altered["owners"][p["worker"]]={}
                self.reject(M["charged_peers"],altered,pair,None)


    def test_sampled_active_and_closed(self):
        for e,p in LANES.items():
            for phase in ("verifier","verified"):
                load,live,_,_,_=fixture(e,phase)
                row=load()
                diag=dict(range=e+"-"+e,status="unavailable",producer_unit=p["producer"],
                          expected_producer_invocation_id=live["invocation"])
                observer=dict(diagnostic_replays=[diag])
                closed=dict(Id=p["producer"],InvocationID="",ActiveState="inactive",ControlGroup="",MainPID="0",
                            Result="success",ExecMainStatus="0",SubState="dead")
                worker=dict(row["owner"],SubState="running")
                fleet=dict(active=[],unit_census={p["producer"]:closed,p["worker"]:worker})
                M["sampled"](e,fleet,observer,live,row)
                for key,wrong in (("MainPID","23"),("ControlGroup","/other"),("InvocationID","9"*32)):
                    altered=deepcopy(fleet)
                    altered["unit_census"][p["worker"]][key]=wrong
                    self.reject(M["sampled"],e,altered,observer,live,row)
                fleet["unit_census"][p["worker"]]=dict(closed,Id=p["worker"])
                if phase=="verified":
                    M["sampled"](e,fleet,observer,live,row)
                    diag["expected_producer_invocation_id"]="9"*32
                self.reject(M["sampled"],e,fleet,observer,live,row)

    @unittest.skipUnless(__import__("os").environ.get("METADATA_V1050")=="1","Opt in to exact V1050 JSON")
    def test_real_1050(self):
        import json
        def read(r):
            path=Path(r["path"])
            before=path.lstat()
            assert path.suffix==".json" and path.resolve(strict=True)==path and path.is_file()
            assert before.st_size<12<<20
            data=path.read_bytes()
            assert sha256(data).hexdigest()==r["sha256"] and path.lstat().st_ctime_ns==before.st_ctime_ns
            return json.loads(data)
        P=M["pin"]
        report=P(M["A"]["DIAG"]/"horizon-foundation-seven-lane-v1050/completion.json","0c0f9b06344c7a62c66d0bdf2913785c1009077dbc059118957789a643d51378")
        doc=read(report)
        cfg,obs,fl=[read(doc[k]) for k in ('configuration','observer','fleet')]
        keys=cfg['joint_91692166']['activation'];active=[keys[k]['sha256'] for k in M['A']['KEYS']]
        b0=dict(schema="foundation-227-eof5-joint-controls-binding-v2", activation=M['A']['arguments'](*active),release=M["G"]["PRIOR_RELEASE"])
        q2=cfg['recovery_delivery256']
        b2=M["binding"](b0,M["QUAL"]["sha256"],*[q2["activation"]["switches"][e]["sha256"] for e in ['212','266']])
        x2=M['scope'](b2,read)
        old=M["K"]
        pair=dict(scope_bindings=x2, delivery256=None, completion253=None, active212=M["A"]["launch"](b0['activation'],read,read(old['PEERS']['212'])['watcher']),active266=old['launch266'](read),peer264=old['peers'](read),prior_proof=cfg["joint_115174703"]["review"]["proof"], switches=q2["review"]["peers"],proof={k:v for k,v in q2["review"]["proof"].items() if k!='checked_tip'},roster=read(x2['roster_release'])['roster'],prior_scope=read(old['QUAL'])['scope_bindings'],activation=b2,report=report,publication_authorized=False)
        pair["peer_states"]={e:dict(phase="replay",registration=pair["active"+e]["registration"],watcher=pair["active"+e]["watcher"],publication_authorized=False) for e in ('212','266')}
        pair.update(M["report_fields"](report,b2,pair,read,M["Q"]["timestamp"](obs["recorded_at_utc"])))
        self.assertEqual(M["archived"](pair,report,b2,read),b2)
        for e in LANES:
            for k,v in (("phase","verified"),("registration",None),("watcher",None),("publication_authorized",True)):
                changed=deepcopy(pair)
                changed["peer_states"][e][k]=v
                self.reject(M["archived"],changed,report,b2,read)


if __name__=="__main__":
    unittest.main()
