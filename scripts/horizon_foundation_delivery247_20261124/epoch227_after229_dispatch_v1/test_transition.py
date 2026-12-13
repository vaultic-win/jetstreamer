"""Offline checks using only local source files and synthetic control records."""
import ast
import copy
import hashlib
import runpy
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace as Bundle
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
EPOCHS = ("229", "231")


def digest(name):
    return hashlib.sha256(("synthetic " + str(name)).encode()).hexdigest()


def service(t, folder, scope, collect=False):
    unit=t.A.COLLECTION if collect else t.A.DISPATCH
    arg="collect" if collect else "dispatch "+scope
    return dict(User="root",LoadState="loaded",DropInPaths="",Type="exec",TasksMax="64",KillMode="control-group",
                Restart="no",NoNewPrivileges="yes",PrivateNetwork="yes",AllowedCPUs=t.A.ADMIN,MemorySwapMax="0",
                MemoryMax=str(1<<30), UMask="0077",ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",
                Job="",InvocationID="",RuntimeMaxUSec="3min",FragmentPath=str(folder/unit),
                ExecStart=f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {folder/'verify-private.py'} {arg} ; ... }}")


def fixture(epoch):
    """Build both chains in memory. Fixed historical hashes are labels, never external input."""
    module=runpy.run_path(str(HERE/"transition.py"), init_globals={"EPOCH":epoch})
    t=Bundle(**module)
    a=t.A
    e231=epoch=="231"
    records={}
    h=dict(bound=lambda ref:records[ref["path"]])
    def ref(path):
        return a.ref(path,digest(path))
    def put(item,doc):
        records[item["path"]]=doc
        return item
    def runtime(name):
        return ref(t.RUNTIME/name)
    original={name:digest(t.OLD/name) for name in a.ORIGINAL_NAMES}
    original["verify-private.py"]=a.L["actor"]
    if e231:
        original[t.SCOPE]=a.L["worker_scope"]
        replaced={name:digest(t.REPLACED/name) for name in a.PREVIOUS_NAMES}
        replaced.update({"verify-private.py":a.PRIOR_ACTOR,
                         "verified-installation.json":a.PREVIOUS_231,
                         t.SCOPE:"959f701167cab1312bf728b1b029c36c56f173ea7a1a6e51d8c82c0d88c65de1"})
        unit=(f"[Service]\nExecStart=/usr/bin/python3 -IB {t.REPLACED}/verify-private.py dispatch {replaced[t.SCOPE]}\n").encode()
    else:
        replaced=original
        renderer=runpy.run_path(str(HERE.parent/"epoch229_99001853_retained/prepare_verification.py"))
        unit=renderer["render"](replaced[t.SCOPE])[a.DISPATCH].encode()
    replaced[a.DISPATCH]=t.sha(unit)
    iid=a.L.get("producer_invocation","1"*32)
    watch_iid=a.L.get("watcher_invocation","2"*32)
    registration=a.ref(t.RUNTIME/"cadence-registration.json",a.L.get("registration",digest("registration")))
    watch=a.ref(t.RUNTIME/"terminal-watcher.json",a.L.get("watch",digest("watch")))
    watcher=dict(ActiveState="active",InvocationID=watch_iid,MainPID="200")
    if not e231:
        watcher.update(AllowedCPUs=a.ADMIN,MemoryMax=str(2<<30),MemorySwapMax="0")
    record=runpy.run_path(str(HERE.parents[2]/a.ORIGINAL))
    assert record["PRODUCER"]==a.L["producer"]
    collector=ref(t.RUNTIME/"collector")
    put(watch,dict(watcher=watcher,registration=registration,publication_authorized=False,
                   unit=record["WATCHER"],artifact=collector))
    guard_iid="c"*32
    token=runtime("tokens/"+iid+"/guard-admission.json")
    if e231:
        token["sha256"]="303108e6ad8f63e5f4f2bbc34c468ca1b223d6c3fed49b32e6e59601437509de"
    reg=dict(unit=a.L["producer"],epoch=int(epoch),invocation_id=iid,profile=a.ref(t.RUNTIME/"profile.json",a.L["profile"]),
             process_start_ticks=42,main_pid=100,guard_plan=runtime("guard-plan.json"),launch_token=token,
             guard_release_fit=runtime("guard-release-fit.json"),admission=runtime("admission.json"),
             active_guard=runtime("guard-receipts/sample-"+guard_iid+".json"))
    if e231:
        for key in ("node_plan","producer_control_release","startup_scope","startup_bootstrap_proof"):
            reg[key]=runtime(key+".json")
    else:
        reg.update(launched=True,terminal_slot=99001853,runner_plan=runtime("runner-plan.json"))
    put(registration,reg)
    inputs=dict(original=original,replaced=replaced,registration=registration,watcher=watch)
    installation=replaced["verified-installation.json" if e231 else "installation.json"]
    t.identify(h,inputs,registration["sha256"],installation)
    t=Bundle(**module["identify"].__globals__)
    release=dict(boot_id="synthetic-boot",native_builds=dict(collector=runtime("accepted-build.json")))
    if e231:
        release[a.L["old_role"]]=dict(collector=collector)
        release_ref=runtime("prior-release.json")
    else:
        release.update(producer_release=runtime("producer-release.json"),collector=collector)
        release_ref=ref(t.OLD/"verification-release.json")
        put(t.REPLACED_INSTALL,dict(prepared=put(ref(t.OLD/"prepared.json"),dict(scope=t.ORIGINAL)),watcher=watch))
    put(release_ref,release)
    old=dict(actor=a.ref(t.OLD/"verify-private.py",a.L["actor"]),guarded_replay_profile=reg["profile"],
             handback_unit=a.DISPATCH,collection_unit=a.COLLECTION,reader=runtime("reader"),verifier_cpus=a.CPUS,
             roster_release=release_ref)
    put(t.ORIGINAL,old)
    sample=dict(schema="jetstreamer-horizon-standalone-guard-sample-v1",guard_sha256=t.GUARD,
                producer_stop_enabled=True,plan=reg["guard_plan"]["path"],plan_sha256=reg["guard_plan"]["sha256"],
                producer_invocation_id=iid,guard_invocation_id=guard_iid,recorded_unix_seconds=250,
                producer=dict(invocation_id=iid,pid=100,cgroup="/system.slice/"+reg["unit"],load_state="loaded",
                              active="active",sub="running",restarts=0,result="success"),
                trip_reason=None,worker_observation_error=None,root_physical_observation_error=None,
                root_physical_observation=dict(exceeds_budget=False))
    put(reg["active_guard"],sample)
    guard_plan=dict(invocation_id=iid,unit=reg["unit"],receipt_directory=str(t.RUNTIME/"guard-receipts"))
    put(reg["guard_plan"],guard_plan)
    guard=record["GUARD"]
    timer_iid="b016827dd0494653baa89c0df935943f" if e231 else "d"*32
    timer=dict(ActiveState="active",Id=guard+".timer",Triggers=guard+".service",InvocationID=timer_iid)
    admission=dict(guard_timer_invocation=timer_iid,guard_plan=reg["guard_plan"],unit=reg["unit"],
                   invocation_id=iid,admission=reg["admission"])
    if e231:
        timer_unit=timer["Id"].replace("-","_2d").replace(".","_2e")
        stamp=dict(Id=timer["Id"],Unit=timer["Triggers"],InvocationID=timer_iid,ActiveState="active",
                   observed_monotonic_usec=1,next_elapse_monotonic_usec=25,typed_deadline_reply="t 25",
                   typed_deadline_query=["/usr/bin/busctl","get-property","org.freedesktop.systemd1",
                       "/org/freedesktop/systemd1/unit/"+timer_unit,"org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic"])
        observed=dict(Id=timer["Triggers"],InvocationID=guard_iid,ActiveState="inactive",ExecMainStatus="0",MainPID="0",Result="success")
        admission.update(schema="foundation-231-99958116-production-first-guard-token-v1",epoch=231,
            publication_authorized=False,guard_plan_readable=reg["guard_plan"],next_guard_monotonic_usec=25,
            guard_sample_readable=a.ref(t.RUNTIME/"guard-proof-readable/sample.json",reg["active_guard"]["sha256"]),
            guard_timer=stamp,completed_guard=observed)
    else:
        deadline=dict(timer_invocation=timer_iid,observed_monotonic_usec=1,next_elapse_monotonic_usec=25)
        admission["guard_deadline"]=deadline
        producer=dict(unit=reg["unit"],producer_invocation_id=iid,main_pid=100,main_pid_start_ticks=42)
        startup=dict(producer=producer,timer=timer,guard_plan=reg["guard_plan"],guard_deadline=deadline)
        fit=dict(schema="foundation-epoch229-99001853-disk-guard-release-fit-v1",invocation_id=iid,publication_authorized=False,
                 startup_release=put(runtime("startup-release.json"),startup),guard_plan=reg["guard_plan"])
        put(reg["guard_release_fit"],fit)
    put(token,admission)
    rows={str(path):dict(sha256=value,identity=[2,i,stat.S_IFREG|0o400,0,0,1,20,10,10])
          for i,(path,value) in enumerate(t.protected_references(h).items(),1)}
    launch=dict(schema="foundation-epoch227-checkpoint-98265248-first-launch-plan-v1",source_revision=t.BUILD,
                restored=t.RESTORED,source_overlay=dict(paths=list(range(17))),publication_authorized=False,replay_admitted=False,
                accepted_controls={k:ref(a.TOOLS/k/"accepted-build.json") for k in ("native","collector","fleet")},
                control_drains={k:dict(unit=k+".service") for k in ("native","collector","fleet")},
                native_release=ref(a.TOOLS/"release.json"))
    launch_ref=put(ref(a.TOOLS/"launch-plan.json"),launch)
    scope=t.render_scope(launch_ref,launch,old)
    stage=t.STAGES/("install-"+epoch+"-v1")
    parts,plan=t.deployment(stage,scope,(HERE/"dispatch.py").read_bytes(),unit)
    previous=dict(device=3,inode=7,target=str(t.REPLACED/a.DISPATCH))
    after=dict(device=3,inode=8,target=str(t.NEW/a.DISPATCH))
    col=dict(device=3,inode=9,target=str(t.OLD/a.COLLECTION))
    plan_ref=put(a.ref(stage/"deployment-plan.json",t.sha(t.encoded(plan))),plan)
    scope_ref=put(a.ref(t.NEW/t.SCOPE,t.sha(parts[t.SCOPE][0])),scope)
    proof=dict(schema=f"foundation-epoch{epoch}-after227-dispatch-prepared-v1",
               source_operator=t.sha((HERE/"transition.py").read_bytes()),stage=str(stage),plan=plan_ref,scope=scope_ref,
               private=t.BUILD,published=t.RESTORED,publication_authorized=False,admission_issued=False,
               checked_tip="9"*40,boot_id=release["boot_id"],collector=release["native_builds"]["collector"],
               replaced_scope=t.REPLACED_SCOPE,replaced_installation=t.REPLACED_INSTALL,worker_scope=t.ORIGINAL,
               registration=registration,watcher=watch,prior_installation=scope["prior_installation"],protected=rows,
               original_links=dict(dispatch=previous,collection=col),reader=old["reader"],launch_plan=launch_ref,
               service_sha256=t.sha(parts[a.DISPATCH][0]),controls=t.proof_fields(launch))
    prepared=put(ref(stage/"prepared.json"),proof)
    members=[dict(m,mode=f"{m['mode']:04o}",bytes=len(parts[m["name"]][0])) for m in plan["members"]]
    seal=dict(schema="jetstreamer-sealed-deployment-receipt-v1",members=members,publication_authorized=False,
              destination=str(t.NEW),plan_sha256=t.sha(t.encoded(plan)),sealer_sha256=t.SEALER,
              replay_launch_authorized=False,remote_mutations=False,r2_mutations=False)
    seal_ref=put(ref(t.NEW/t.CATALOG),seal)
    intent=t.installation_record(proof,prepared,seal_ref,previous,after,col)
    if e231:
        predecessor=put(ref(t.REPLACED/"installation.json"),dict(collection_link=col,replacement_link=previous))
        put(t.REPLACED_INSTALL,dict(scope=t.REPLACED_SCOPE,worker_scope=t.ORIGINAL,registration=registration,watcher=watch,
                                    switched=True,prior_installation=scope["prior_installation"],installation=predecessor))
    active=dict(process_start_ticks={reg["unit"]:reg["process_start_ticks"],record["WATCHER"]:100},timer=timer,
                guard=dict(sample=reg["active_guard"],recorded=sample["recorded_unix_seconds"]))
    managers={a.DISPATCH:service(t,t.NEW,scope_ref["sha256"]),a.COLLECTION:service(t,t.OLD,scope_ref["sha256"],True)}
    verified=dict(schema=f"foundation-epoch{epoch}-after227-dispatch-verified-installation-v1",managers=managers,
        switched=True,original_link_retained=True,original_files_unchanged=True,publication_authorized=False,
        unit_started_by_operator=False,admission_issued=False,scope=scope_ref,registration=registration,watcher=watch,
        prior_installation=scope["prior_installation"],prepared=prepared,seal=seal_ref,installed_tip="9"*40,
        installation=put(ref(t.NEW/"installation.json"),intent),before=active,after=copy.deepcopy(active),
        worker_scope=t.ORIGINAL,replaced_scope=t.REPLACED_SCOPE,replaced_installation=t.REPLACED_INSTALL)
    root=put(ref(t.NEW/"verified-installation.json"),verified)
    return Bundle(**locals())



class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=[fixture(epoch) for epoch in EPOCHS]
        cls.epochs=[f.t for f in cls.cases]

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,TypeError,KeyError,ValueError)):
            fn(*args)

    def test_evidence_uses_only_saved_controls(self):
        for f in self.cases:
            with patch("subprocess.check_output",side_effect=AssertionError("live query")):
                report=f.t.evidence(f.h,f.root["sha256"])
            self.assertEqual(report["schema"],"foundation-epoch"+f.epoch+"-after227-dispatch-report-v1")
            self.assertEqual(report["prior_custody_mapping"],{})
            self.assertIs(report["installed_only"],True)
            self.assertIs(report["publication_authorized"],False)
            refs=report["additive_references"]
            self.assertEqual(refs["verified_installation"],f.root)
            self.assertEqual(refs["worker_scope"],f.t.ORIGINAL)
            self.assertEqual(refs["replaced_installation"],f.t.REPLACED_INSTALL)
            self.assertEqual(refs["launch_plan"],f.launch_ref)
            self.assertEqual(refs["roster_release"],f.launch["native_release"])
            self.assertTrue(f.launch["accepted_controls"].items()<=refs.items())
            self.assertEqual(len(refs),16)
            self.assertEqual(len(f.rows),28 if f.e231 else 22)

    def test_reject_foreign_scope_operator_controls_and_identity(self):
        for f in self.cases:
            def verify():return f.t.evidence(f.h,f.root["sha256"])
            verify()
            cases=[(f.verified,("publication_authorized","admission_issued","original_files_unchanged","unit_started_by_operator",
                                "original_link_retained","switched","registration","watcher","worker_scope","replaced_installation")),
                   (f.proof,("source_operator","private","published","registration","scope","controls","boot_id","reader","collector")),
                   (f.intent,("scope","retained_link","actor","registration","previous_link","collection_link","worker_scope")),
                   (f.scope,("actor","plan","actor_source","runtime_seconds","registration","reader","guarded_replay_profile",
                             "admin_cpu","handback_unit","verifier_unit","collection_unit","verifier_cpus","verification_roster",
                             "native","collector","roster_release","admission_issued","publication_authorized")),
                   (f.verified["after"],("process_start_ticks","timer")),
                   (f.verified["after"]["guard"],("recorded","sample")),
                   (f.seal,("schema","sealer_sha256","destination","r2_mutations","publication_authorized","replay_launch_authorized")),
                   (f.seal["members"][0],("name","source","mode","sha256","bytes")),
                   (f.watcher,("InvocationID","MainPID","ActiveState")),
                   (f.reg,("invocation_id","process_start_ticks","unit","profile")),
                   (f.admission,("invocation_id","guard_timer_invocation","guard_plan","admission"))]
            for obj,names in cases:
                for name in names:
                    with self.subTest(epoch=f.epoch,name=name), patch.dict(obj,{name:"changed"}):
                        self.reject(verify)
            for key,row in f.rows.items():
                for idx,value in ((2,stat.S_IFREG|0o600),(3,1000),(5,2)):
                    bad=row["identity"][:]
                    bad[idx]=value
                    with self.subTest(epoch=f.epoch,path=key,idx=idx),patch.dict(row,identity=bad):
                        self.reject(verify)
                with patch.dict(row,sha256=digest("foreign")):self.reject(verify)
            with patch.dict(f.launch,source_revision=f.t.RESTORED):self.reject(verify)
            verify()

    def test_predecessor_cannot_be_skipped_or_relabelled(self):
        for f in self.cases:
            t=f.t
            args=(f.registration["sha256"],f.installation)
            t.identify(f.h,f.inputs,*args)
            for index in (0,1):
                bad=list(args)
                bad[index]=digest("unbound")
                self.reject(t.identify,f.h,f.inputs,*bad)
            for key in ("original","replaced"):
                for name in ("verify-private.py",t.SCOPE,"installation.json"):
                    bad=copy.deepcopy(f.inputs)
                    bad[key]=dict(bad[key])
                    bad[key][name]=digest("foreign")
                    if f.e231 and name=="installation.json":
                        continue  # Both installation hashes are subsequently bound by the e0cd receipt.
                    self.reject(t.identify,f.h,bad,*args)
            t.identify(f.h,f.inputs,*args)
            if f.e231:
                previous=f.h["bound"](t.REPLACED_INSTALL)
                for key in ("scope","worker_scope","registration","watcher","prior_installation","switched"):
                    with patch.dict(previous,{key:"wrong"}):
                        self.reject(t.evidence,f.h,f.root["sha256"])
            else:
                prior=f.h["bound"](t.REPLACED_INSTALL)
                with patch.dict(prior,watcher={}):self.reject(t.evidence,f.h,f.root["sha256"])
            t.evidence(f.h,f.root["sha256"])

    def test_guard_identity_freshness_and_health(self):
        for f in self.cases:
            t=f.t
            t.healthy(f.reg,f.sample,250)
            t.healthy(f.reg,f.sample,268)
            for when in (249,269):
                self.reject(t.healthy,f.reg,f.sample,when)
            for obj,keys in [(f.sample,("schema","producer_stop_enabled","guard_sha256","plan_sha256","producer_invocation_id",
                                       "trip_reason","worker_observation_error","root_physical_observation_error")),
                              (f.sample["producer"],("pid","invocation_id","cgroup","load_state","active","sub","restarts","result")),
                              (f.sample["root_physical_observation"],("exceeds_budget",))]:
                for key in keys:
                    with patch.dict(obj,{key:"changed"}):self.reject(t.healthy,f.reg,f.sample,250)

    def test_guard_timers_bound_to_original_launch(self):
        for f in self.cases:
            if f.e231:
                fn=f.t.timer_231
                args=(f.reg,f.guard_plan,f.admission,f.sample)
                substitutions=[(f.stamp,("typed_deadline_reply","typed_deadline_query","Unit","Id","InvocationID")),
                               (f.observed,("InvocationID","ActiveState","Result","MainPID"))]
            else:
                fn=f.t.timer_229
                args=(f.reg,f.guard_plan,f.startup,f.fit,f.admission)
                substitutions=[(f.producer,("unit","producer_invocation_id","main_pid_start_ticks","main_pid")),
                               (f.timer,("Id","InvocationID","ActiveState","Triggers")),
                               (f.deadline,("timer_invocation","observed_monotonic_usec","next_elapse_monotonic_usec"))]
            self.assertEqual(fn(*args),f.timer)
            for row,keys in substitutions:
                for key in keys:
                    with patch.dict(row,{key:"wrong"}):self.reject(fn,*args)
            self.assertEqual(fn(*args),f.timer)

    def test_watcher_records_precede_hook(self):
        for f in self.cases:
            t=f.t
            live=t.watcher_properties(f.watcher)
            self.assertEqual(live["OnSuccess"],f.a.DISPATCH)
            self.assertEqual(live["AllowedCPUs"],f.a.ADMIN)
            self.assertEqual(live["MemorySwapMax"],"0")
            self.reject(t.watcher_properties,live)
            self.reject(t.watcher_properties,dict(f.watcher,InvocationID="0"*32))
            self.reject(t.watcher_properties,dict(f.watcher,MainPID="0"))

    def test_no_additional_service_edit_or_member(self):
        for f in self.cases:
            t=f.t
            self.assertEqual(set(f.parts),{t.A.DISPATCH,t.SCOPE,"verify-private.py"})
            prefix=f.unit.split(b"ExecStart=")[0]
            expected=f"ExecStart=/usr/bin/python3 -IB {t.NEW}/verify-private.py dispatch {f.scope_ref['sha256']}\n".encode()
            self.assertEqual(f.parts[t.A.DISPATCH],(prefix+expected,0o444))
            actor=(HERE/"dispatch.py").read_bytes()
            self.assertEqual(f.parts["verify-private.py"],(actor,0o400))
            self.assertEqual(f.parts[t.SCOPE],(t.encoded(f.scope),0o400))
            self.reject(t.deployment,f.stage,f.scope,actor+b"x",f.unit)
            self.reject(t.deployment,f.stage,f.scope,actor,f.unit+b"ExecStart=/bad\n")
            t.verify_seal(f.parts,f.plan,f.seal)
            for key in ("mode","name","sha256","bytes"):
                bad=copy.deepcopy(f.seal)
                bad["members"][0][key]="changed"
                self.reject(t.verify_seal,f.parts,f.plan,bad)

    def test_direct_link_file_identity_and_original_mode(self):
        for t in self.epochs:
            for folder in {t.OLD,t.NEW,t.REPLACED}:
                old=t.EPOCH=="229" and folder==t.OLD
                unit=t.A.DISPATCH
                target=folder/unit
                def fake(mode):
                    return Bundle(st_mode=mode,st_uid=0,st_gid=0,st_nlink=1,st_dev=4,st_ino=5)
                link=fake(stat.S_IFLNK|0o777)
                file=fake(stat.S_IFREG|(0o400 if old else 0o444))
                args=[t.SYSTEM/unit,target,link,str(target),target,file,file,"hash","hash",old]
                t.A.validate_unit_link(*args)
                self.reject(t.A.validate_unit_link,*args[:-1],not old)
                for idx in (2,5,6):
                    bad=copy.copy(args[idx])
                    if idx==6:bad.st_ino+=1
                    else:bad.st_uid=1000
                    self.reject(t.A.validate_unit_link,*args[:idx],bad,*args[idx+1:])
                self.reject(t.A.validate_unit_link,*args[:3],"/wrong",*args[4:])
                self.reject(t.A.validate_unit_link,*args[:-2],"wrong",old)


    def test_restart_recovers_only_the_two_exact_inodes(self):
        for t in self.epochs:
            old=dict(device=3,inode=7,target=str(t.REPLACED/t.A.DISPATCH))
            new=dict(device=3,inode=8,target=str(t.NEW/t.A.DISPATCH))
            intent=dict(previous_link=old,replacement_link=new)
            self.assertEqual(t.switch_layout(intent,old,new),"pending")
            self.assertEqual(t.switch_layout(intent,new,old),"exchanged")
            for current,backup in ((old,old),(new,new),(new,dict(old,inode=9)),(dict(new,device=4),old)):
                self.reject(t.switch_layout,intent,current,backup)
            if t.EPOCH=="231":
                wrong=dict(old,target=str(t.OLD/t.A.DISPATCH))
                self.reject(t.switch_layout,dict(intent,previous_link=wrong),wrong,new)

    def test_handler_identity_both_pid1_spellings(self):
        for t in self.epochs:
            for collect,folder in ((False,t.REPLACED),(False,t.NEW),(True,t.OLD)):
                unit=t.A.COLLECTION if collect else t.A.DISPATCH
                digest=t.REPLACED_SCOPE["sha256"]
                props=service(t,folder,digest,collect)
                t.validate_handler(props,unit,folder,digest)
                t.validate_handler(dict(props,FragmentPath=str(t.SYSTEM/unit)),unit,folder,digest)
                for key in props:
                    changed=dict(props,**{key:"different"})
                    self.reject(t.validate_handler,changed,unit,folder,digest)
                self.reject(t.validate_handler,dict(props,ExecStart=props["ExecStart"]*2),unit,folder,digest)

    def test_previous_invocation_blocks_transition(self):
        for t in self.epochs:
            ops=dict(drained=lambda unit:None,props=lambda unit,fields:dict(InvocationID=""))
            with patch("subprocess.check_output",return_value=b""):
                t.no_attempt(ops)
                self.reject(t.no_attempt,dict(ops,props=lambda unit,fields:dict(InvocationID="a"*32)))
            with patch("subprocess.check_output",return_value=b"prior invocation"):
                self.reject(t.no_attempt,ops)

    def test_installer_contains_no_unit_start_or_stop(self):
        body=(HERE/"transition.py").read_text()
        tree=ast.parse(body)
        system_calls=[node.value for node in ast.walk(tree) if isinstance(node,ast.Constant) and node.value=="systemctl"]
        self.assertEqual(system_calls,["systemctl"])
        self.assertIn('h["run"]("systemctl", "daemon-reload")',body)
        self.assertNotIn('os.unlink(',body)
        self.assertNotIn('os.replace(',body)
        self.assertIn("renameat2",body)
        self.assertIn("no_attempt(h)",body)

    def test_worker_vector_unchanged_at_each_lane(self):
        for t in self.epochs:
            path=HERE.parents[2]/t.A.ORIGINAL
            assert t.sha(path.read_bytes())==t.A.ORIGINAL_FILES["verify-private.py"]
            v=runpy.run_path(str(path))
            tree=ast.parse(path.read_text())
            prop,=[n for n in ast.walk(tree) if isinstance(n,ast.Assign)
                   and any(isinstance(key,ast.Name) and key.id=="opts" for key in n.targets)]
            self.assertEqual(t.A.worker_properties(),eval(compile(ast.Expression(prop.value),str(path),"eval"),v))
            self.assertEqual(v["UNIT"],t.A.UNIT)
            self.assertEqual(v["DISPATCH"],t.A.DISPATCH)
            self.assertEqual(v["COLLECTION"],t.A.COLLECTION)

if __name__=="__main__":
    unittest.main()
