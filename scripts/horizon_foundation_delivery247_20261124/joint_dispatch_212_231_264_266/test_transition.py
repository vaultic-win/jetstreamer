"""Offline metadata tests. Future controls are synthetic in memory and are never emitted."""
import ast
import copy
import json
from pathlib import Path
import runpy
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROLES=("native","collector","fleet")
EPOCHS=("212","231","264","266")
def transition(epoch):
    return SimpleNamespace(**runpy.run_path(str(HERE/"transition.py"),init_globals=dict(EPOCH=epoch)))

def historic(ref):
    path=Path(ref["path"])
    assert path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<32<<20
    raw=path.read_bytes()
    assert T.sha(raw)==ref["sha256"]
    return json.loads(raw)

def reference(path):
    path=Path(path)
    assert path.is_file() and path.stat().st_size<32<<20
    return T.A.ref(path,T.sha(path.read_bytes()))

def h():
    return dict(reference=reference,bound=historic)

def success(name):
    return "test "+name+" ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"

def role(kind, donor, row, spec, files):
    """A synthetic compiler chain exercises admission links without writing any file."""
    kit=Path(row["kit"])
    unit=row["unit"]
    iid=str(1+ROLES.index(kind))*32
    names=("launch.json","admission.json","output/build.json","accepted-build.json",
           "sources.json","build.py","admit.py","account_controller.py")
    refs={key:T.A.ref(kit/key,T.sha(("in-memory "+kind+key).encode())) for key in names}
    inputs=("build.py","admit.py","account_controller.py","sources.json")
    for name in inputs:
        refs[name]["sha256"]=T.sha(files[kind+"/"+name])
    owner=dict(MainPID="1234",InvocationID=iid,ControlGroup="/system.slice/"+unit,AllowedCPUs="8-11",MemoryMax=str(6<<30),MemorySwapMax="0")
    launch=dict(owner=owner,admission=refs["admission.json"])
    quote=dict(cpus=[8,9,10,11],siblings=[72,73,74,75],ram_bytes=6<<30,persistent_bytes=128<<20,
                margins=dict(hard_ram=1,available_ram=1,disk=1))
    admission=dict(unit=unit,roster_release=T.DONOR_RELEASE,actor=refs["build.py"],source=refs["sources.json"],
                   fit=quote,private_tmpfs_bytes=1<<30,duration_seconds=row["maximum_seconds"],publication_authorized=False)
    drain=dict(build=refs["output/build.json"],invocation_id=iid,launch=refs["launch.json"],
               physically_drained=True,pid1_success="s=synthetic-fixture",publication_authorized=False,unit=unit)
    seal=dict(schema="jetstreamer-sealed-deployment-receipt-v1",sealer_sha256=T.SEALER,destination=str(kit),
              members=[dict(name=name,mode="0444",sha256=refs[name]["sha256"]) for name in inputs],
              plan_sha256=row["plan"]["sha256"],publication_authorized=False,remote_mutations=False,
              r2_mutations=False,replay_launch_authorized=False)
    field="compiled_depfiles" if kind=="collector" else "per_depfile_source_hashes"
    new=copy.deepcopy(donor)
    new.update(launch=refs["launch.json"],native_build=refs["output/build.json"],pid1_success=drain["pid1_success"],
               invocation_id=iid,source_revision=T.BUILD,artifact=T.A.ref(kit/"output"/Path(donor["artifact"]["path"]).name,"a"*64))
    new["source_hashes"]=T.A.translated(donor["source_hashes"],T.ALIASES,T.ADDITIONS)
    new[field]={name:T.A.translated(rows,T.ALIASES,T.ADDITIONS) for name,rows in donor[field].items()}
    for test in T.SELECTED[kind]:
        new["additional_exact_tests"][test["name"]]=success(test["name"])
    if kind=="collector":
        proof=dict(producer_admitted=False,source_manifest=refs["sources.json"],invocation_id=iid,admission=refs["admission.json"],
                   publication_authorized=False,compiled_checkout=T.BUILD,final_checkout=T.BUILD,tests=new["retained_tests"],
                   artifact=new["artifact"],source_inputs=new["source_hashes"],per_depfile_source_inputs=new[field],
                   additional_exact_tests=new["additional_exact_tests"])
    else:
        new.update(inputs=refs["sources.json"],admission=refs["admission.json"])
        proof={key:value for key,value in new.items() if key not in ("pid1_success","launch","native_build")}
    docs={"accepted-build.json":new,"verified-drain.json":drain,"launch.json":launch,"admission.json":admission,
          "output/build.json":proof,T.CATALOG:seal}
    return docs,refs,kit

def service(t,folder,scope,collect=False):
    unit=t.A.COLLECTION if collect else t.A.DISPATCH
    arg="collect" if collect else "dispatch "+scope
    return dict(User="root",LoadState="loaded",DropInPaths="",Type="exec",TasksMax="64",KillMode="control-group",
                Restart="no",NoNewPrivileges="yes",PrivateNetwork="yes",AllowedCPUs=t.A.ADMIN,MemorySwapMax="0",
                MemoryMax=str(1<<30), UMask="0077",ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",
                Job="",InvocationID="",RuntimeMaxUSec="3min",FragmentPath=str(folder/unit),
                ExecStart=f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {folder/'verify-private.py'} {arg} ; ... }}")

T=transition("212")


class Joint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.epochs=[transition(e) for e in EPOCHS]
        compiler=runpy.run_path(str(T.CONTROLS/"prepare.py"))
        cls.preflight=compiler["R"]["preflight_document"](T.R["ACTUAL_PREFLIGHT"])
        cls.files,cls.report=compiler["generated"](cls.preflight,False)
        cls.rows=json.loads(cls.files["prepared-kits.json"])
        assert cls.report["aggregate_sha256"]==T.AGGREGATE and cls.report["prepared"]==T.PREPARED
        cls.before={k:historic(T.PREVIOUS[k]) for k in ROLES}
        cls.spec={k:json.loads(cls.files[k+"/sources.json"]) for k in ROLES}
        cls.data={k:role(k,cls.before[k],cls.rows[k],cls.spec[k],cls.files) for k in ROLES}
        cls.builds={k:cls.data[k][0]["accepted-build.json"] for k in ROLES}
        cls.refs={k:cls.data[k][1]["accepted-build.json"] for k in ROLES}
        cls.controls=dict(controls={k:dict(acceptance=cls.refs[k]) for k in ROLES},compiler_plan=T.prepared_kits(T.PREPARED),
                          release=T.A.ref(T.A.V/(T.KIT+"native")/"native-roster-release.json","1"*64))
        cls.release=dict(schema="foundation-private-verification-roster-release-v1",producer_admitted=False,
                         publication_authorized=False,source_revision=T.BUILD,build=cls.refs["native"],roster=cls.builds["native"]["artifact"])
        cls.args=SimpleNamespace(revision=T.BUILD,published=T.RESTORED)

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,ValueError)):
            fn(*args)

    def scope(self,t):
        return t.render_scope(self.args,dict(PRODUCER=t.A.L["producer"]),historic(t.ORIGINAL),self.controls)

    def test_generation_identity(self):
        self.assertEqual(len({t.NEW for t in self.epochs}),4)
        for t in self.epochs:
            self.assertEqual(t.A.identify(t.NEW/"verify-private.py"),t.EPOCH)
            self.reject(t.A.identify,t.OLD/"verify-private.py")
            self.reject(t.A.identify,t.NEW/"dispatch.py")
            self.assertEqual(t.REPLACED==t.OLD,t.EPOCH=="231")
            self.assertEqual(t.OLD_COLLECTOR_COUNT,{"212":145,"231":151,"264":139,"266":149}[t.EPOCH])
        self.reject(transition,"230")

    def test_preserve_historical_receipts(self):
        protected=0
        for t in self.epochs:
            a=t.A
            v=a.original()
            self.assertEqual(a.capture(h(),False),t.PREDECESSOR)
            scope=historic(t.ORIGINAL)
            release=historic(scope["roster_release"])
            self.assertEqual(len(historic(release["native_builds"]["collector"])["source_hashes"]),t.OLD_COLLECTOR_COUNT)
            if t.EPOCH=="231":
                self.assertEqual(a.check_231(v,h(),t.PREDECESSOR),(scope,release))
            rows=t.preserved(h(),unused=False)
            protected+=len(rows)
            self.assertEqual(rows,t.preserved(h(),unused=False))
            self.assertEqual(set(rows).issuperset(str(t.REPLACED/n) for n in a.BEFORE),True)
            self.assertEqual(set(rows).issuperset(str(t.OLD/n) for n in a.ORIGINAL_FILES),True)
            self.assertEqual(t.watcher_properties(historic(t.WATCHER)["watcher"])["OnSuccess"],a.DISPATCH)
            self.reject(t.watcher_properties,dict(historic(t.WATCHER)["watcher"],InvocationID="0"*32))
        self.assertEqual(protected,98)

    def test_231_guard_token_checks_original_registration_and_deadline(self):
        t=self.epochs[1]
        reg=historic(t.REGISTRATION)
        plan, token, sample=[historic(reg[k]) for k in ("guard_plan","launch_token","active_guard")]
        def check():return t.timer_231(reg,plan,token,sample)
        timer=check()
        self.assertEqual(timer["Triggers"],token["guard_timer"]["Unit"])
        self.assertEqual(timer["InvocationID"],token["guard_timer_invocation"])
        for record in (reg,plan,token,sample,token["guard_timer"],token["completed_guard"]):
            names=record if record in (token,token["guard_timer"],token["completed_guard"]) else (
                {"invocation_id","unit","main_pid","guard_plan","admission","active_guard","launch_token","receipt_directory",
                 "guard_invocation_id","producer_invocation_id"} & set(record))
            for name in names:
                with self.subTest(name=name),patch.dict(record,{name:"foreign"}):
                    with self.assertRaises((TypeError,AssertionError,KeyError)):check()

    def test_historic_profile_and_startup(self):
        for t in self.epochs:
            reg=historic(t.REGISTRATION)
            if t.EPOCH=="231":continue
            start=historic(t.A.ref(t.RUNTIME/"startup-release.json",t.STARTUP))
            plan=historic(reg["guard_plan"])
            t.verify_startup(reg,start,plan)
            for key in ("invocation_id","main_pid","process_start_ticks","guard_plan","unit"):
                self.reject(t.verify_startup,dict(reg,**{key:None}),start,plan)
            self.reject(t.verify_startup,reg,start,dict(plan,receipt_directory="/tmp"))
            self.assertEqual(reg["profile"],self.scope(t)["guarded_replay_profile"])

    def test_guard_provenance_and_freshness(self):
        for t in self.epochs:
            reg=historic(t.REGISTRATION)
            sample=historic(reg["active_guard"] if t.EPOCH=="231" else historic(t.A.ref(t.RUNTIME/"startup-release.json",t.STARTUP))["published_sample"])
            now=sample["recorded_unix_seconds"]
            t.healthy(reg,sample,now)
            for bad in (now-1,now+19):
                self.reject(t.healthy,reg,sample,bad)
            for key in ("guard_sha256","plan_sha256","producer_invocation_id","trip_reason","worker_observation_error","root_physical_observation_error"):
                self.reject(t.healthy,reg,dict(sample,**{key:"invalid"}),now)
            for key in ("pid","invocation_id","cgroup","result","active","restarts"):
                self.reject(t.healthy,reg,dict(sample,producer=dict(sample["producer"],**{key:"wrong"})),now)

    def test_compiled_maps_and_all_exact_selectors(self):
        for k in ROLES:
            before=self.before[k]
            build=self.builds[k]
            self.assertEqual(T.maps(k,before,build),dict(native=345,collector=154,fleet=716)[k])
            for key in ("source_revision","tests_passed","publication_authorized","source_hashes"):
                self.reject(T.maps,k,before,dict(build,**{key:"bad"}))
            field="compiled_depfiles" if k=="collector" else "per_depfile_source_hashes"
            self.reject(T.maps,k,before,dict(build,**{field:{}}))
            for name in [test["name"] for test in T.SELECTED[k]]+[next(iter(before["additional_exact_tests"]))]:
                changed=dict(build["additional_exact_tests"])
                changed[name]="0 passed; 0 failed; 1 ignored"
                self.reject(T.maps,k,before,dict(build,additional_exact_tests=changed))

    def test_build_admissions_and_drains(self):
        for k in ROLES:
            docs,refs,kit=self.data[k]
            T.build_links(k,self.before[k],docs,refs,kit)
            for name,field in (("launch.json","admission"),("verified-drain.json","physically_drained"),
                               ("verified-drain.json","pid1_success"),("admission.json","roster_release"),
                               ("admission.json","duration_seconds"),("admission.json","private_tmpfs_bytes"),
                               ("output/build.json","invocation_id"),("output/build.json","source_manifest" if k=="collector" else "inputs")):
                changed=copy.deepcopy(docs)
                changed[name][field]=False
                self.reject(T.build_links,k,self.before[k],changed,refs,kit)
            broken=copy.deepcopy(docs)
            broken["admission.json"]["fit"]["margins"]["disk"]=-1
            self.reject(T.build_links,k,self.before[k],broken,refs,kit)

    def test_exact_compiler_plan(self):
        for k in ROLES:
            docs,_,_=self.data[k]
            args=[self.rows[k],self.before[k],self.builds[k],self.rows[k]["unit"],docs[T.CATALOG],self.spec[k]]
            T.compiler_plan(k,*args)
            for field in ("physical_cpus","maximum_seconds","descriptor","worktree","admission_release","additional_tests","source_revision"):
                self.reject(T.compiler_plan,k,dict(self.rows[k],**{field:None}),*args[1:])
            if k!="collector":
                self.reject(T.compiler_plan,k,dict(self.rows[k],preflight=dict(self.preflight,sha256="0"*64)),*args[1:])

    def test_registry(self):
        prior=historic(T.DONOR_REGISTRY)
        native=self.builds["native"]
        selectors=prior["selectors"]+[r["name"] for r in T.SELECTED["native"]]
        reg=dict(schema=prior["schema"],source_revision=T.BUILD,native_source_revision=T.BUILD,native_acceptance=self.refs["native"],
                 native_launch=native["launch"],native_release=self.controls["release"],selectors=selectors,
                 compiled_input_count=345,fleet_test_execution_claimed=False)
        args=(native,self.refs,self.controls["release"],prior)
        T.check_registry(reg,*args)
        for key in reg:
            self.reject(T.check_registry,dict(reg,**{key:None}),*args)
        self.reject(T.check_registry,dict(reg,selectors=selectors[:-1]),*args)

    def test_future_controls_reject_lane_crossing(self):
        for t in self.epochs:
            base=self.scope(t)
            old=historic(t.ORIGINAL)
            t.validate_scope(base,self.builds,self.release,old)
            for field in base:
                v=base[field]
                if isinstance(v,dict):edit=dict(v,path="/different")
                elif isinstance(v,bool):edit=not v
                else:edit="wrong"
                self.reject(t.validate_scope,dict(base,**{field:edit}),self.builds,self.release,old)
            other=next(x for x in self.epochs if x.EPOCH!=t.EPOCH)
            self.reject(t.validate_scope,self.scope(other),self.builds,self.release,old)
            self.reject(t.validate_scope,base,self.builds,dict(self.release,producer_admitted=True),old)
            bad=dict(self.builds,collector=dict(self.builds["collector"],invocation_id=self.builds["native"]["invocation_id"]))
            self.reject(t.validate_scope,base,bad,self.release,old)
            for k in ROLES:
                bad=dict(self.builds)
                bad[k]=dict(bad[k],source_revision=t.RESTORED)
                self.reject(t.validate_scope,base,bad,self.release,old)

    def render(self,t):
        unit=(t.REPLACED/t.A.DISPATCH).read_bytes()
        src=(HERE/"dispatch.py").read_bytes()
        gate=(HERE.parents[2]/t.GATE_PATH).read_bytes()
        rows,plan=t.deployment(Path("/synthetic"),self.scope(t),src,gate,unit)
        return unit,src,gate,rows,plan

    def test_only_dispatch_executable_and_scope_are_retargeted(self):
        for t in self.epochs:
            unit,src,gate,rows,plan=self.render(t)
            self.assertEqual(set(rows),{t.A.DISPATCH,"verify-private.py","source-gate.py",t.SCOPE})
            target=rows[t.A.DISPATCH][0]
            self.assertEqual(target,unit.replace(str(t.REPLACED).encode(),str(t.NEW).encode()).replace(
                t.REPLACED_SCOPE["sha256"].encode(),t.sha(rows[t.SCOPE][0]).encode()))
            self.assertNotIn(t.A.COLLECTION,rows)
            self.assertEqual(t.sha(rows["verify-private.py"][0]),t.ACTOR)
            for bad in ((src+b"x",gate,unit),(src,gate+b"x",unit),(src,gate,unit+b"x")):
                self.reject(t.deployment,Path("/synthetic"),self.scope(t),*bad)

    def test_exact_four_member_seal(self):
        for t in self.epochs:
            _,_,_,rows,plan=self.render(t)
            members=[dict(m,mode=f"{m['mode']:04o}",bytes=len(rows[m["name"]][0])) for m in plan["members"]]
            seal=dict(schema="jetstreamer-sealed-deployment-receipt-v1",members=members,publication_authorized=False,
                      destination=str(t.NEW),plan_sha256=t.sha(t.encoded(plan)),sealer_sha256=t.SEALER,
                      replay_launch_authorized=False,remote_mutations=False,r2_mutations=False)
            t.verify_seal(rows,plan,seal)
            for key in ("mode","name","sha256","bytes"):
                bad=copy.deepcopy(seal)
                bad["members"][0][key]="changed"
                self.reject(t.verify_seal,rows,plan,bad)
            for key in ("destination","plan_sha256","sealer_sha256","replay_launch_authorized","remote_mutations","r2_mutations"):
                self.reject(t.verify_seal,rows,plan,dict(seal,**{key:"wrong"}))

    def test_restart_recovers_only_the_two_exact_inodes(self):
        for t in self.epochs:
            old=dict(device=3,inode=7,target=str(t.REPLACED/t.A.DISPATCH))
            new=dict(device=3,inode=8,target=str(t.NEW/t.A.DISPATCH))
            intent=dict(previous_link=old,replacement_link=new)
            self.assertEqual(t.switch_layout(intent,old,new),"pending")
            self.assertEqual(t.switch_layout(intent,new,old),"exchanged")
            for current,backup in ((old,old),(new,new),(new,dict(old,inode=9)),(dict(new,device=4),old)):
                self.reject(t.switch_layout,intent,current,backup)
            if t.EPOCH=="264":
                wrong=dict(old,target=str(t.OLD/t.A.DISPATCH))
                self.reject(t.switch_layout,dict(intent,previous_link=wrong),wrong,new)

    def test_keep_every_predecessor_link(self):
        for t in self.epochs:
            if t.EPOCH=="231":continue
            prior=historic(t.REPLACED_INSTALL)
            dispatch,collect=prior["replacement_link"],prior["collection_link"]
            links={prior["retained_link"]:prior["previous_link"]}
            if t.EPOCH=="264":
                earliest=historic(prior["replaced_installation"])
                links[earliest["retained_link"]]=earliest["previous_link"]
            def link(p,target):
                record=links[str(p)]
                assert str(target)==record["target"]
                return record
            with patch.dict(t.predecessor_links.__globals__,link_id=link):
                self.assertEqual(t.predecessor_links(h(),dispatch,collect),dict(dispatch=dispatch,collection=collect))
                self.reject(t.predecessor_links,h(),dict(dispatch,inode=-1),collect)
                self.reject(t.predecessor_links,h(),dispatch,dict(collect,device=-2))
                for path,r in list(links.items()):
                    with patch.dict(links,{path:dict(r,inode=-3)}):
                        self.reject(t.predecessor_links,h(),dispatch,collect)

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

    def test_direct_link_file_identity(self):
        for t in self.epochs:
            unit=t.A.DISPATCH
            target=t.NEW/unit
            fake=lambda m:SimpleNamespace(st_mode=m,st_uid=0,st_gid=0,st_nlink=1,st_dev=4,st_ino=5)
            link=fake(stat.S_IFLNK|0o777)
            file=fake(stat.S_IFREG|0o444)
            args=[t.SYSTEM/unit,target,link,str(target),target,file,file,"hash","hash"]
            t.A.validate_unit_link(*args)
            for idx in (2,5,6):
                bad=copy.copy(args[idx])
                if idx==6:bad.st_ino+=1
                else:bad.st_uid=1000
                self.reject(t.A.validate_unit_link,*args[:idx],bad,*args[idx+1:])
            self.reject(t.A.validate_unit_link,*args[:3],"/wrong",*args[4:])
            self.reject(t.A.validate_unit_link,*args[:-1],"wrong")

    def test_original_link_recovery_requires_evidence(self):
        for t in self.epochs:
            path=t.NEW/"dispatch-scope.json"
            proof=dict(scope=t.A.ref(path,"a"*64),service_sha256="b"*64,prior_installation=self.scope(t)["prior_installation"])
            old=dict(device=3,inode=1,target=str(t.REPLACED/t.A.DISPATCH))
            after=dict(device=3,inode=2,target=str(t.NEW/t.A.DISPATCH))
            col=dict(device=3,inode=3,target=str(t.OLD/t.A.COLLECTION))
            intent=t.installation_record(proof,{},None,old,after,col)
            self.assertEqual(intent["worker_scope"],t.ORIGINAL)
            self.assertEqual(intent["replaced_scope"],t.REPLACED_SCOPE)
            self.assertEqual(intent["replaced_installation"],t.REPLACED_INSTALL)
            self.assertEqual(intent["units"][t.A.COLLECTION],t.A.ref(t.OLD/t.A.COLLECTION,t.A.ORIGINAL_FILES[t.A.COLLECTION]))
            self.assertEqual(t.switch_layout(intent,after,old),"exchanged")
            refs={str(t.NEW/"installation.json"):intent,str(path):self.scope(t)}
            helpers=dict(bound=lambda ref:refs[ref["path"]],reference=lambda path:intent["actor"] if path.name=="verify-private.py" else intent["units"].get(path.name,{"path":str(path)}),
                         props=lambda unit,_:service(t,t.OLD if unit==t.A.COLLECTION else t.NEW,"a"*64,unit==t.A.COLLECTION))
            with patch.dict(t.A.installed.__globals__,checked_unit_link=lambda *args:None):
                self.assertEqual(t.A.installed({},helpers,proof["scope"]),intent)
                for key in ("worker_scope","replaced_scope","replaced_installation","registration","watcher","actor","scope"):
                    refs[str(t.NEW/"installation.json")]=dict(intent,**{key:None})
                    self.reject(t.A.installed,{},helpers,proof["scope"])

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


    def test_accepted_combination_is_a_single_release(self):
        m=runpy.run_path(str(HERE/"combined_evidence.py"))
        self.assertEqual(m["TRANSITION_SHA"],T.sha((HERE/"transition.py").read_bytes()))
        p=runpy.run_path(str(HERE.parent/"epoch229_99001853_retained/peer_dispatches.py"))
        boot="12345678-1234-5678-9abc-123456789abc"
        records={}
        for t in self.epochs:
            lane=p["routing"](t.EPOCH)
            row=dict(self.refs,roster_release=self.controls["release"],registration=t.REGISTRATION,
                     watcher=t.WATCHER,worker_scope=t.ORIGINAL,prepared=t.A.ref(t.KITS_DIRECTORY/t.EPOCH/"prepared.json","a"*64))
            for key, name in (("scope","dispatch-scope"),("verified_installation","verified-installation"),
                              ("installation","installation")):
                row[key]=t.A.ref(lane["new"]/(name+".json"),t.sha((key+t.EPOCH).encode()))
            records[t.EPOCH]=dict(epoch=t.EPOCH,refs=row,controls=self.controls,boot=boot)
        builds=dict(roster=self.refs["native"],collector=self.refs["collector"],fleet=self.refs["fleet"])
        def lookup(epoch, digest):
            assert records[epoch]["refs"]["verified_installation"]["sha256"]==digest
            return records[epoch]
        for mask in range(16):
            closed=[e for i,e in enumerate(EPOCHS) if mask&(1<<i)]
            choices=[("closed" if e in closed else records[e]["refs"]["verified_installation"]["sha256"]) for e in EPOCHS]
            with patch.dict(m["combine"].__globals__,receipts=lookup):proof=m["combine"](choices)
            self.assertEqual(p["coverage"](proof,choices,builds,boot),set(closed))
            self.assertTrue(proof["installation_only"])
            self.assertFalse(proof["replay_admitted"] or proof["verification_admitted"] or proof["publication_authorized"])
        for name in ("controls","boot","epoch"):
            changed=copy.deepcopy(records)
            changed["264"][name]="different"
            self.reject(m["same_release"],changed,[])
        for key in ("scope","registration","watcher","verified_installation","worker_scope","installation"):
            changed=copy.deepcopy(records)
            changed["264"]["refs"][key]=records["266"]["refs"][key]
            self.reject(m["same_release"],changed,[])
        for bad in (["closed"]*3,["closed"]*5,["invalid"]*4,["CLOSED"]*4):
            self.reject(m["combine"],bad)
        self.reject(m["same_release"],records,["264"])

    def test_generated_source_maps_at_private_restored_and_operator_commits(self):
        import subprocess
        repo=HERE.parents[2]
        def git(*args,stdin=None):
            return subprocess.check_output(["git","--no-replace-objects","-c","safe.directory="+str(repo),"-C",str(repo),*args],input=stdin)
        tool=runpy.run_path(str(repo/T.GATE_PATH))
        gate=dict(git=git,verify_rows=lambda rows,rev:tool["verify_rows"](rows,rev,git))
        tip=git("rev-parse","HEAD").decode().strip()
        rows=T.A.validate_sources(gate,self.builds,self.before,T.BUILD,T.RESTORED,tip,T.ACTOR)
        self.assertEqual(rows[T.A.SOURCE],T.ACTOR)
        self.assertEqual(len(rows),941)
        self.assertEqual(rows[T.ALIASES[T.A.REGISTRY]["compiled_copy"]],T.REGISTRY_SHA)
        self.reject(T.A.validate_sources,gate,self.builds,self.before,T.BUILD,T.BUILD,tip,T.ACTOR)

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
