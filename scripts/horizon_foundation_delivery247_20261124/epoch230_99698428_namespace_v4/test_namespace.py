"""Offline tests only. Genuine metadata and local Git plus synthetic, in-memory receipts."""
import ast
import copy
import datetime
import json
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
A = SimpleNamespace(**runpy.run_path(str(HERE/"prepare.py")))
F = SimpleNamespace(**runpy.run_path(str(HERE/"fixture.py")))
P,D,N,W = A.P,A.D,A.P.N,F.W


def synthetic_report():
    base=Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1006")
    reference=N.pin(base/"completion.json","a"*64)
    completion=dict(observer=N.pin(base.parent/"horizon-resume-observer-20261120-v1006.json","b"*64),
        fleet=N.pin(base/"fleet.json","c"*64),controls={key:P.REFS[key] for key in ("native","fleet")})
    observer=dict(recorded_at_utc="2026-12-12T15:53:56Z",cadence=dict(observation_reason="routine",
        minimum_interval_seconds=1800,routine_minimum_interval_enforced=True,
        next_routine_observation_not_before_utc="2026-12-12T16:23:56Z"))
    fleet=dict(observer_receipt=completion["observer"]["path"],observer_sha256=completion["observer"]["sha256"],
        first_epoch=201,last_epoch=300,sampled_at_utc=observer["recorded_at_utc"])
    stamp=datetime.datetime.fromisoformat(observer["recorded_at_utc"]).timestamp()
    return reference,completion,observer,fleet,stamp


def mutate(record,keys,value):
    result=copy.deepcopy(record)
    d=result
    for k in keys[:-1]:
        d=d[k]
    if value is None:
        del d[keys[-1]]
    else:
        d[keys[-1]]=value
    return result


def fake_row():
    return dict(kind="worker",path=W.WORKER,destination=W.WORKER,sha256=W.WORKER_SHA,
        device=66305,inode=12294047,size=8972560,mtime_ns=10,ctime_ns=11,uid=0,gid=0,mode=0o555)


class Namespace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = P.history()
        cls.pair = P.controls(P.INTEGRATION)
        cls.files = {phase:A.render_files(phase,cls.history,cls.pair,P.INTEGRATION,A.mapping())
                     for phase in (P.EOF,)}
        cls.plans = {phase:json.loads(files["namespace-plan.json"]) for phase,files in cls.files.items()}
        cls.plans[P.NEG]=D.bound(D.bound(P.DENIAL)["namespace_plan"])

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,ValueError,KeyError,TypeError)):
            fn(*args)

    def test_real_source_lineage_and_drain(self):
        P.validate_source(*self.history)
        build,candidate,route,packet,binding,bank,old,prior=self.history
        self.assertEqual(build["invocation_id"],D.bound(build["launch"])["owner"]["InvocationID"])
        self.assertTrue(all(build[k]==v for k,v in D.bound(build["build"]).items()))
        self.assertEqual(packet["expected_producer"],P.UPSTREAM)
        self.assertEqual(candidate["closure_binding"],route["closure_binding"])
        self.assertEqual(prior["worker"],candidate["worker"])
        self.assertEqual(bank["result"]["replay_entries_processed"],0)
        self.assertEqual(old["pid1_drains"][0]["cursor"],bank["pid1_success_cursor"])
        self.assertEqual(binding["required_strict_scope"]["positions"],23727)

    def test_all_forty_checkpoint_fields(self):
        for i,row in enumerate(self.history[1]["required_checkpoint_chain"]):
            self.assertEqual(len(row),10)
            for key,v in row.items():
                with self.subTest(slot=row["slot"],field=key):
                    self.reject(P.validate_source,*mutate(self.history,(1,"required_checkpoint_chain",i,key),
                                not v if type(v) is bool else v+1 if type(v) is int else "different"))

    def test_source_rejects_closure_and_custody_drift(self):
        for path,value in (
            ((0,"cgroup_drained"),False), ((0,"normal_test_count"),5), ((0,"source_revision"),"a"*40),
            ((1,"successor_strict_overlap_verified"),True), ((1,"raw_write_translation"),True),
            ((1,"strict_all_record_fields_required"),False), ((1,"full","positions"),32783),
            ((1,"required_strict_scope","blocks"),22499), ((1,"held_inputs","slot-to-cid","size"),1),
            ((1,"held_inputs","bootstrap","inode"),1), ((1,"held_inputs","genesis","mode"),0o600),
            ((1,"held_inputs","cid-to-offset-and-size","path"),"/foreign"), ((4,"producer_invocation"),"f"*32),
            ((4,"verifier_invocation"),"a"*32), ((5,"result","replay_entries_processed"),1),
            ((5,"result","checkpoint","next_write_version"),117325814528), ((5,"guard_drained"),False),
            ((7,"worker_started"),True)):
            self.reject(P.validate_source,*mutate(self.history,path,value))

    def test_actual_corrected_pair(self):
        self.assertEqual(self.pair["cpu_correction"]["restored_inputs"],836)
        self.assertEqual(len(self.pair["ledger"]),9)
        self.assertEqual(self.pair["controls"]["collector"],D.ACCEPTED["collector"])
        for name,count,selectors in (("native",311,138),("fleet",684,53)):
            row=self.pair["ledger"][name]
            self.assertEqual((row["compiled_inputs"],row["tests"]),(count,selectors))
            self.assertEqual(row["accepted"],P.REFS[name])
            old,actual=D.bound(N.ACCEPTED[name]),D.bound(row["accepted"])
            self.reject(P.X.compare,D,N,name,old,old)
            self.reject(P.X.compare,D,N,name,old,mutate(actual,("source_hashes",P.X.DISK),"a"*64))
            self.reject(P.X.compare,D,N,name,old,mutate(actual,("additional_exact_tests",next(iter(actual["additional_exact_tests"]))),""))

    def test_stock_copy_source_and_eof_loop(self):
        node=D.git("show",P.STOCK+":jetstreamer-node/src/historical.rs").decode()
        worker=D.git("show",P.STOCK+":historical-runtime/v1_6_20/worker/src/main.rs").decode()
        self.assertIn("Command::new(&bound_executable.path)",node)
        self.assertIn("bound_permissions.mode() & !0o222",node)
        self.assertIn("while let Some(request) = read_frame::<Request, _>(&mut input)?",worker)
        self.assertIn("Ok(())",worker.split("fn main() -> io::Result<()> {")[1].split("fn write_worker_response")[0])

    def test_failed_v1_is_retained_and_exact(self):
        d=P.previous_failure()
        W.worker(D.bound(P.FAILED_SCOPE)["worker_binding"])
        self.assertEqual(d["inputs"]["fixture.py"]["sha256"],"91b4c834037837b73bf2456a58dc85754efc4f62c9b56eba198ff2ebbea3ac47")
        self.assertEqual(D.ref(P.OLD/"fixture.py")["sha256"],"d04967bc6b70958da4043ccfd8c2180f57ad0fef8327529f2fcbc8feb5df7775")
        self.assertIn('f"ReadWritePaths={FIXTURE}"',(P.OLD/"fixture.py").read_text())
        for phase,plan in self.plans.items():
            self.assertNotEqual(P.kit(phase),P.FAILED_KIT)
            self.assertNotEqual(P.unit(phase),P.FAILED_UNIT)
            self.assertTrue(P.root(phase).name.endswith("-fixture-v3" if phase==P.NEG else "-fixture-v4"))
            self.assertEqual(plan["failed_namespace"],P.FAILED)
        for key,value in [(("guard_started",),True),(("production_admitted",),True),
                          (("properties","MainPID"),"1"),(("properties","ControlGroup"),"/system.slice"),
                          (("properties","NoExecPaths"),""),(("properties","ReadWritePaths"),""),
                          (("scope","sha256"),"f"*64),(("pid1_events",0,"INVOCATION_ID"),"a"*32)]:
            self.reject(P.failure_policy,mutate(d,key,value))

    def test_failed_v2_parent_and_guard_are_retained(self):
        old=P.previous_parent_failure()
        for phase,d in self.plans.items():
            self.assertEqual(d["failed_parent"],P.FAILED_PARENT)
            self.assertEqual(d["failed_parent_scope"],old["scope"])
            self.assertNotEqual(P.kit(phase),P.PARENT_KIT)
            self.assertNotEqual(P.root(phase),P.PARENT_ROOT)
            self.assertNotEqual(P.unit(phase),P.PARENT_UNIT)
        for key,value in [(("invocation",),"a"*32),(("guard_started",),False),(("guard_drained",),False),
                (("properties","ControlGroup"),"/system.slice"),(("guard","properties","Result"),"failed"),
                (("guard","pid1_events",1,"INVOCATION_ID"),"0"*32),(("worker_started",),True),
                (("production_admitted",),True),(("root_uid",),1000),(("root_mode",),"0o700"),
                (("scope","sha256"),"a"*64),(("error",),"foreign"),(("previous_failure",),None)]:
            self.reject(P.parent_failure_policy,mutate(old,key,value))

    def test_stock_cli_and_previous_private_root(self):
        common=P.V/"horizon230-99641735-corrected-workerless-dec10-v1/fixture.py"
        self.assertEqual(D.ref(common)["sha256"],"cbbb4681ab1371e600650279f7b528f5c202d1f3abc1d5c2a376b009851f08e9")
        self.assertIn("def mkdir(p, mode=0o700,uid=1000,gid=1000)",common.read_text())
        self.assertIn("mkdir(FIXTURE)",(P.OLD/"fixture.py").read_text())
        source=D.git("show",P.STOCK+":jetstreamer-node/src/main.rs").decode()
        for text in ("parent_metadata.uid() != effective_user_id()", "parent_metadata.mode() & 0o022 != 0",
                     "metadata.permissions().mode() & 0o077 != 0", "root_metadata.dev() != destination_metadata.dev()",
                     'for child in ["evidence", "locks", "work"]', 'replay_scratch_dir.join(".historical-runtime")',
                     'snapshot verification: {} snapshot hash(es) loaded from {}', 'explicit_verify != Some(true)'):
            self.assertIn(text,source)
        for d in self.plans.values():
            self.assertEqual(d["argv"][1],"230")
            self.assertEqual(d["argv"][3],"--verify")
            self.assertIn("--qualification-end-slot=99698428",d["argv"])
            self.assertTrue(d["argv"][4].startswith("--snapshot-archive="+d["run_root"]+"/input/snapshot-99665644-"))
            self.assertIn("--epoch-hashes="+d["run_root"]+"/metadata/epoch-hashes.txt",d["argv"])
            self.assertIn("--horizon-output="+d["run_root"]+"/output/epoch-230-slots-99665645-99698428.jet",d["argv"])

    def test_owner_policy_both_phases(self):
        for phase,d in self.plans.items():
            root=P.root(phase)
            owners={}
            for name in ("root",*P.MUTABLE,"input","metadata","ledger/compact-indexes","ledger/compact-indexes/230"):
                owner=(0,0,0o555) if name.startswith("ledger/") else (0,1000,0o550) if name in ("input","metadata") else (1000,1000,0o700)
                owners[name]=dict(uid=owner[0],gid=owner[1],mode=owner[2],device=10,inode=len(owners)+1)
            F.owner_policy(d,root,owners)
            for key,value in [(("root","uid"),0),(("root","mode"),0o770),(("root","mode"),0o702),
                              (("state","device"),11),(("state","mode"),0o750),(("ledger","uid"),0),
                              (("scratch","mode"),0o775),(("input","uid"),1000),(("metadata","mode"),0o770),
                              (("receipts","inode"),1),(("ledger/compact-indexes/230","mode"),0o777)]:
                self.reject(F.owner_policy,d,root,mutate(owners,key,value))
            for key in (("environment","JETSTREAMER_PRIVATE_RUN_ROOT"),("argv",2),("argv",8),("environment","TMPDIR")):
                self.reject(F.owner_policy,mutate(d,key,"/foreign"),root,owners)
            prior=copy.deepcopy(owners)
            prior["root"].update(uid=0,mode=0o750)
            self.reject(F.owner_policy,d,root,prior)

    def test_each_mutable_path_has_direct_noexec_and_only_eof_copy_is_executable(self):
        for phase,d in ((P.EOF,self.plans[P.EOF]),):
            root=P.root(phase)
            with patch.dict(F.settings.__globals__,{"PHASE":phase,"FIXTURE":root,"KIT":P.kit(phase)}):
                settings=dict(s.split("=",1) for s in F.settings(d))
            writable={str(root/n) for n in P.MUTABLE}
            exception={str(W.DIR)} if phase==P.EOF else set()
            readonly={str(root/n) for n in P.READ_ONLY}
            noexec=set(settings["NoExecPaths"].split())
            self.assertEqual(set(settings["ReadWritePaths"].split()),writable)
            self.assertEqual(set(settings["ReadOnlyPaths"].split()),readonly)
            self.assertEqual(set(settings.get("ExecPaths","").split()),exception)
            self.assertTrue((writable|readonly|{str(root),W.WORKER,"/tmp","/var/tmp"})<=noexec)
            self.assertTrue(exception.isdisjoint(noexec))
            for alias in [*d["readonly_bindings"],*d["metadata_aliases"]]:
                self.assertIn(alias["destination"],noexec)

    def test_vfs_flags_do_not_come_from_superblock_or_ancestor(self):
        for phase in (P.NEG,P.EOF):
            root=P.root(phase)
            rows=[(root,"ro,noexec")]+[(root/n,"rw,noexec") for n in P.MUTABLE]+[(root/n,"ro,noexec") for n in P.READ_ONLY]
            if phase==P.EOF:rows.append((W.DIR,"rw"))
            text="".join(f"{i+5} 1 259:1 / {path} {flags} - ext4 /dev/example rw,relatime\n" for i,(path,flags) in enumerate(rows))
            mounts=W.parse_mountinfo(text)
            result=F.writable_mounts(mounts,root,phase)
            self.assertEqual(set(result),{str(p) for p,_ in rows})
            for i,(path,flags) in enumerate(rows):
                for key,value in (("flags",["rw","ro","noexec"]),("filesystem","tmpfs"),("super_flags",["ro"]),
                                 ("flags",["rw"] if path!=W.DIR else ["rw","noexec"])):
                    changed=mutate(mounts,(i,key),value)
                    if key=="flags":changed[i]["super_flags"]=["rw","noexec"]
                    self.reject(F.writable_mounts,changed,root,phase)
            self.reject(F.writable_mounts,mounts+[mounts[1]],root,phase)
            self.reject(F.writable_mounts,mounts+[dict(mounts[1],target=str(root/"scratch/foreign"),flags=["rw"])],root,phase)

    def test_rendered_eof_only_kit(self):
        for phase,data in self.files.items():
            self.assertEqual(len(data),13)
            for name,b in data.items():
                if name.endswith(".py"):
                    ast.parse(b)
            d=self.plans[phase]
            self.assertIn(D.sha(data["namespace-plan.json"]).encode(),data["fixture.py"])
            self.assertNotIn(b"__NAMESPACE_PHASE__",data["fixture.py"])
            self.assertNotIn(b"__SEALED_NAMESPACE_PLAN_SHA__",data["fixture.py"])
            self.assertEqual(D.sha(data["source-candidate.json"]),P.CANDIDATE["sha256"])
            self.assertEqual(D.sha(data["epoch-hashes.txt"]),self.history[1]["checkpoint_names"]["sha256"])
            self.assertEqual(d["controls"],P.REFS)
            self.assertEqual(d["worker_cpu"],38)
            self.assertEqual(d["guard_cpu"],39)
            self.assertEqual(d["exclusive_cpus"],[38,39,102,103])
            self.assertIn("--qualification-end-slot=99698428",d["argv"])
            self.assertEqual(d["allows_worker_eof"],phase==P.EOF)
            self.assertFalse(d["production_admitted"])
            self.assertEqual(d["source_candidate"],P.CANDIDATE)
            self.assertEqual(len(d["readonly_bindings"]),4)
            self.assertTrue(all(Path(r["destination"]).is_relative_to(P.root(phase)) for r in d["readonly_bindings"]))
            self.assertNotIn(str(P.OLD_ROOT),json.dumps([d["argv"],d["environment"]]))
            self.assertNotIn(str(P.PRODUCTION)+"/",json.dumps([d["argv"],d["environment"]]))
            with patch.dict(F.settings.__globals__,{"PHASE":phase,"FIXTURE":P.root(phase),"KIT":P.kit(phase),"PREPARATION":P.kit(phase)/"namespace-plan.json"}):
                F.metadata_aliases(d)
                settings=F.settings(d)
                execs=[s for s in settings if s.startswith("ExecPaths=")]
                self.assertEqual(execs,["ExecPaths="+str(W.DIR)] if phase==P.EOF else [])
                [bind]=[s for s in settings if s.startswith("BindReadOnlyPaths=")]
                self.assertEqual(len(bind.split()),6)
                for flag in ("User=1000","Group=1000","PrivateNetwork=yes","PrivateMounts=yes","MemoryMax=2G",
                             "NoNewPrivileges=yes","CapabilityBoundingSet=","AllowedCPUs=38","MemorySwapMax=0"):
                    self.assertIn(flag,settings)

    def test_report_pair_timing(self):
        reference,completion,observer,fleet,stamp=synthetic_report()
        def check(r,c,o,f,t):
            records={item["path"]:body for item,body in ((r,c),(c["observer"],o),(c["fleet"],f))}
            return P.report(r,t,lambda ref:records[ref["path"]])
        self.assertEqual(check(reference,completion,observer,fleet,stamp+1559)["deadline_unix_seconds"],stamp+1800)
        for path,value in (((0,"path"),reference["path"].replace("v1006","v1005")),
            ((1,"controls","native"),N.ACCEPTED["native"]), ((1,"controls","fleet"),N.ACCEPTED["fleet"]),
            ((2,"cadence","observation_reason"),"event"), ((2,"cadence","minimum_interval_seconds"),600),
            ((2,"cadence","routine_minimum_interval_enforced"),False), ((3,"observer_sha256"),"f"*64),
            ((3,"last_epoch"),299), ((3,"sampled_at_utc"),"2026-12-12T16:00:00Z")):
            self.reject(check,*mutate([reference,completion,observer,fleet,stamp],path,value))
        for delta in (-1,1560,1800):
            self.reject(check,reference,completion,observer,fleet,stamp+delta)

    def test_delivery_and_active_266_charge(self):
        completion,c,_,_,_=synthetic_report()
        g=P.G
        def owner(name,cpus,mem,i):
            return dict(process_start_ticks=123+i,memory_current_bytes=g//2,
                  systemd=dict(Id=name,ActiveState="active",InvocationID=str(i)*32,MainPID=str(1800+i),
                    ControlGroup="/system.slice/"+name,MemorySwapMax="0",AllowedCPUs=cpus,MemoryMax=str(mem*g)))
        owners={N.PRODUCER:owner(N.PRODUCER,"56-61",192,1), N.WATCHER:owner(N.WATCHER,"63",2,2),
                D.PUBLISHER:owner(D.PUBLISHER,"20-21",4,3)}
        guard=dict(producer=dict(owners[N.PRODUCER]["systemd"]),unit=N.GUARD,executable=D.bound(N.PROFILE)["guard"],
                   timer=N.GUARD.removesuffix(".service")+".timer",timer_invocation_id="b"*32,maximum_root_physical_bytes=160*g)
        cap=dict(combined_host_and_periodic_memory_reserve_bytes=10*g,required_hard_memory_bytes=208*g,
            required_remaining_memory_bytes=208*g-3*g//2,protected_226_suffix_state="verified-closed",
            candidate_total_memory_bytes=0,candidate_disk_bytes=0,fits=True,active_delivery_256_evidence_bytes=g,
            host_total_memory_bytes=1024*g,available_memory_bytes=512*g,available_disk_bytes=1024*g,required_disk_bytes=400*g)
        census=dict(schema="foundation-active-capacity-census-v1",capacity=cap,owners=owners,completion=completion,
            observer=c["observer"],fleet=c["fleet"],publication_authorized=False,admission_issued=False,remote_mutations=False,
            r2_mutations=False,checkpoint_227_controllers=[],periodic_guards={"266":guard},active_delivery_256_launch=True,
            active_hourly_266_registration=N.pin(N.RUNTIME/"cadence-registration.json","e"*64))
        quote=dict(owners=sorted(owners),guards=[N.GUARD],registered_controller_227=None,
            held_mounts={"snapshot":dict(active=False,application_ram_bytes=26*g)},held_and_auxiliary_ram_bytes=26*g,
            auxiliary=[],cpus=[38,39],siblings=[102,103],ram_bytes=P.RAM,persistent_bytes=P.DISK,extra_266_disk=0,
            margins=dict(hard_ram=(1024-208-3-26)*g,available_ram=270*g,disk=600*g))
        def check(census,quote):
            with patch.dict(P.charges.__globals__,{"diagnostic":lambda r: c if r==completion else None}):
                return P.check_fit(census,quote,completion,P.RAM,P.DISK)
        self.assertEqual(check(census,quote),quote)
        for path,value in (
            ((0,"owners",N.PRODUCER,"systemd","AllowedCPUs"),"56-59"),
            ((0,"owners",N.WATCHER,"systemd","AllowedCPUs"),"62"),
            ((0,"owners",N.WATCHER,"process_start_ticks"),0),
            ((0,"owners",N.WATCHER),None), ((0,"active_delivery_256_launch"),False),
            ((0,"capacity","active_delivery_256_evidence_bytes"),0),
            ((0,"periodic_guards","266","producer","InvocationID"),"e"*32),
            ((0,"periodic_guards","266","timer_invocation_id"),"0"*32),
            ((0,"periodic_guards","266","executable"),N.pin("/foreign","a"*64)),
            ((0,"active_hourly_266_registration"),None), ((0,"capacity","required_disk_bytes"),500*g),
            ((1,"held_and_auxiliary_ram_bytes"),0), ((1,"cpus"),[0,1]), ((1,"siblings"),[101,102]),
            ((1,"margins","disk"),-1), ((1,"guards"),[]), ((1,"owners"),sorted([N.PRODUCER,N.WATCHER]))):
            self.reject(check,*mutate([census,quote],path,value))

    def test_denial_scope_and_unique_kernel_event(self):
        record=D.bound(P.DENIAL)
        d=D.bound(record["scope"])
        result=D.bound(record["stdout"])
        trace=Path(record["trace"]["path"]).read_text()
        run=P.root(P.NEG)
        prior=D.bound(P.V3_EOF_SCOPE)
        eof=self.plans[P.EOF] | dict(worker_binding=prior["worker_binding"],custody_before=prior["custody_before"])
        args=[record,eof,result,trace,d]
        F.validated_denial(*args)
        for path,value in (((0,"producer_drained"),False), ((0,"guard_drained"),False),
            ((0,"publication_authorized"),True), ((0,"trace","sha256"),"a"*64), ((0,"worker_started"),True),
            ((1,"worker_binding","inode"),13), ((1,"custody_before","retained"),"other"),
            ((1,"required_denial","sha256"),"a"*64),((1,"failed_eof","sha256"),"a"*64),
            ((1,"source_files"),d["source_files"]), ((4,"source_revision"),"a"*40),
            ((2,"returncode"),0), ((2,"uid1000_input_opens"),False), ((4,"phase"),P.EOF)):
            self.reject(F.validated_denial,*mutate(args,path,value))
        for bad in (trace+trace,trace.replace("EACCES","ENOENT"),trace.replace("historical-parent","foreign"),""):
            self.reject(F.denied_worker_exec,result["node_log"],bad,run/"scratch/.historical-runtime")

    def test_actual_v3_failure(self):
        f=P.previous_eof_failure()
        for path in (("guard","started"),("publication_authorized",),("worker_started",),("production_admitted",)):
            self.reject(P.eof_failure_policy,mutate(f,path,True))
        for path,value in ((("guard","drained"),False),(("producer_drained",),False),(("guard","owner","LoadState"),"loaded"),
                           (("owner","MainPID"),"1"),(("owner","ControlGroup"),"/bad"),(("inputs","denial","sha256"),"f"*64)):
            self.reject(P.eof_failure_policy,mutate(f,path,value))
        line=(P.V3_EOF/"stderr").read_text().splitlines()[0]
        rows=json.loads(line.removeprefix("E230 mountinfo VFS and superblocks "))
        rows=[dict(m,device="259:1") for m in rows]
        self.reject(F.writable_mounts,rows,P.V3_EOF_ROOT,P.EOF)
        scratch=next(row for row in rows if row["target"]==str(P.V3_EOF_ROOT/"scratch"))
        child=dict(scratch,target=str(P.V3_EOF_ROOT/"scratch/worker-execution-proof"),flags=["rw","nosuid","relatime"],mount_id=99999)
        F.writable_mounts(rows+[child],P.V3_EOF_ROOT,P.EOF)
        for change in (dict(flags=["rw","noexec"]),dict(flags=["ro"]),dict(device="0:7"),dict(mount_id=577)):
            self.reject(F.writable_mounts,rows+[child|change],P.V3_EOF_ROOT,P.EOF)

    def test_real_v3_source_set_and_no_second_negative(self):
        P.v3_sources(P.V3_SOURCE)
        self.assertEqual(F.PHASE,P.EOF)
        self.reject(A.render_files,P.NEG,self.history,self.pair,P.INTEGRATION,A.mapping())
        self.reject(F.settings,self.plans[P.NEG])
        self.reject(F.launch,None,None)
        self.assertEqual(P.render(P.NEG,self.history,self.pair,P.V3_SOURCE,self.plans[P.NEG]["source_files"]),self.plans[P.NEG])

    def test_qualified_e266_exec_paths(self):
        kit=P.V/"horizon266-115161723-retained-worker-eof-dec12-v2"
        donor=D.bound(P.pin(kit/"verified-drain.json","cbd87b12450267a985a7c4fd5f701d42b03515e2e2975dc67a8728108d3efd7b"))
        self.assertEqual(donor["runner"],P.pin(kit/"fixture.py","478b570aad000feb2538a5bcc5b50ce0db6b450fe7bef6651facf05fedc653b6"))
        script=D.file(donor["runner"]).read_text()
        self.assertIn("ExecPaths={RUN}/scratch/worker-execution-proof",script)
        self.assertIn("ReadWritePaths={RUN}/state {RUN}/scratch {RUN}/output {RUN}/observer {KIT}/bootstrap-proof'",script)
        self.assertIn("NoExecPaths={RUN} {RUN}/state {RUN}/scratch ",script)
        proof=D.bound(donor["stdout"])["worker_exec_proof"]
        self.assertTrue(donor["copied_worker_eof_qualified"] and donor["fixture_drained"] and proof["child_reaped"])
        self.assertEqual(proof["copy_mount_flags"],["rw","nosuid","relatime"])
        self.assertEqual(proof["source_mount_flags"],["ro","nosuid","nodev","noexec"])
        self.assertEqual(proof["stdin_bytes_sent"],0)
        self.assertEqual(proof["returncode"],0)
        settings=dict(row.split("=",1) for row in F.settings(self.plans[P.EOF]))
        self.assertNotIn(str(W.DIR),settings["ReadWritePaths"].split())
        self.assertEqual(settings["ExecPaths"],str(W.DIR))
        self.assertIn(str(W.DIR.parent),settings["NoExecPaths"].split())
        self.assertIn(str(W.DIR.parent),settings["ReadWritePaths"].split())

    def test_copied_worker_proof(self):
        src=fake_row()
        d=self.plans[P.EOF]|dict(worker_binding=src,negative_drain=P.pin(P.kit(P.NEG)/"verified-drain.json","a"*64))
        release=P.pin(P.kit(P.EOF)/"release.json","f"*64)
        ready=dict(scope_sha256="6"*64,pid=122,invocation="1"*32,namespace=dict(device=4,inode=5),groups=[1000])
        child=dict(target=str(W.DIR),flags=["rw"],device="259:1",mount_id=7,filesystem="ext4")
        parent=dict(child,target=str(W.DIR.parent),flags=["rw","noexec"],mount_id=8)
        ready["directory_mounts"]={str(W.DIR):child,str(W.DIR.parent):parent}
        meta=dict(W.source_fields(src),inode=135,uid=1000,gid=1000)
        proof=dict(schema="foundation-230-99698428-guarded-worker-eof-proof-v1",source_candidate=P.CANDIDATE,
            denial=d["negative_drain"],release=release,scope_sha256=ready["scope_sha256"],producer_invocation=ready["invocation"],
            producer_pid=122,unit=W.UNIT,worker_binding=src,source_mount_flags=["ro","noexec"],
            copy=dict(path=str(W.COPY),sha256=W.WORKER_SHA,identity=meta),copy_mount=dict(child),exe_identity=dict(meta),child_pid=123,child_start_ticks=101,
            child_parent_pid=122,child_cgroup="0::/system.slice/"+W.UNIT,child_namespace=dict(ready["namespace"]),
            groups=[1000],no_new_privileges=1,uids=[1000]*4,gids=[1000]*4,capabilities={k:0 for k in W.CAPS},
            returncode=0,stdout_bytes=0,stderr_bytes=0,stdin_bytes=0,protocol_frames=0,reaped=True,
            initialize_sent=False,replay_requested=False,publication_authorized=False,elapsed_seconds=0.5)
        args=[proof,d,ready["scope_sha256"],ready,release]
        W.validate(*args)
        for path,value in (
            ((0,"protocol_frames"),1), ((0,"stdin_bytes"),1), ((0,"returncode"),1), ((0,"stderr_bytes"),1),
            ((0,"reaped"),False), ((0,"capabilities","CapBnd"),1), ((0,"child_parent_pid"),0),
            ((0,"child_namespace","inode"),123), ((0,"groups"),[0]), ((0,"source_mount_flags"),["ro"]),
            ((0,"copy_mount","flags"),["rw","noexec"]), ((0,"copy","identity","inode"),12294047),
            ((0,"copy","sha256"),"a"*64), ((0,"exe_identity","inode"),99), ((0,"denial","sha256"),"0"*64),
            ((0,"worker_binding","mode"),0o750), ((0,"release","path"),"/tmp/fake"), ((0,"elapsed_seconds"),5.1),
            ((1,"phase"),P.NEG), ((1,"production_admitted"),True)):
            # Receipt and scope remain separate JSON objects even when their original fields were identical.
            independent=[copy.deepcopy(x) for x in args]
            self.reject(W.validate,*mutate(independent,path,value))

    def test_privilege_and_namespace_policy(self):
        status=dict(Uid="1000 1000 1000 1000",Gid="1000 1000 1000 1000",Groups="1000",
                    NoNewPrivs="1",**{k:"0" for k in W.CAPS})
        self.assertEqual(W.credentials(status),[1000])
        for k in W.CAPS:
            self.reject(W.credentials,status|{k:"100"})
        for k,v in (("Groups","0 1000"),("Uid","0 0 0 0"),("Gid","0 0 0 0"),("NoNewPrivs","0")):
            self.reject(W.credentials,dict(status,**{k:v}))
        src=fake_row()
        mount=dict(target=W.WORKER,flags=["ro","noexec"],filesystem="ext4")
        with patch.dict(W.private_binding.__globals__,{"identity":lambda _:W.source_fields(src)}):
            W.private_binding(src,[mount])
            for bad in ([],[mount,mount],[mount|dict(flags=["ro"])],[mount|dict(flags=["rw","noexec"])],
                        [mount|dict(filesystem="tmpfs")],[mount|dict(target="/foreign")]):
                self.reject(W.private_binding,src,bad)


    def test_exact_root_worker_and_copy_route(self):
        profile=self.plans[P.EOF]|dict(worker_binding=fake_row())
        W.policy(profile)
        for name,wrong in (("mode",0o550),("gid",1000),("device",0),("inode",12294048),
                           ("size",8972561),("path","/unbound"),("sha256","e"*64)):
            self.reject(W.policy,mutate(profile,("worker_binding",name),wrong))
        for name,wrong in (("maximum_seconds",6),("maximum_bytes",64<<20),("probe_directory","/tmp"),
                           ("guard_required",False),("protocol_frames",1),("source_noexec",False)):
            self.reject(W.policy,mutate(profile,("worker_execution_route",name),wrong))

    def test_guard_sample_and_immutable_copy(self):
        u=P.unit(P.NEG)
        kit=P.kit(P.NEG)
        guard=self.plans[P.NEG]["guard"]
        plan=P.pin(kit/"guard-plan.json","f"*64)
        ready=dict(invocation="a"*32,pid=111,scope_sha256="c"*64)
        sample=dict(schema="jetstreamer-horizon-standalone-guard-sample-v1",
            producer_invocation_id=ready["invocation"],producer=dict(pid=111,invocation_id=ready["invocation"],
            cgroup="/system.slice/"+u),plan=plan["path"],plan_sha256=plan["sha256"],guard_sha256=guard["sha256"],
            producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),
            root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,
            remote_mutations=False,scratch_deleted=False,guard_invocation_id="d"*32)
        F.G.validate_sample(sample,ready,u,plan,guard)
        for path,x in ((("producer","pid"),112),(("producer","cgroup"),"/other"),(("producer_stop_enabled",),False),
                (("workers",),[[1,2]]),(("trip_reason",),"budget"),(("guard_sha256",),"a"*64),
                (("root_physical_observation","exceeds_budget"),True),(("plan_sha256",),"c"*64)):
            self.reject(F.G.validate_sample,mutate(sample,path,x),ready,u,plan,guard)
        original=dict(device=1,inode=2,size=3,mtime_ns=4,ctime_ns=5,uid=0,gid=0,mode=0o600)
        proof=dict(schema="foundation-230-99698428-readable-guard-proof-v1",producer_invocation=ready["invocation"],
            producer_pid=111,scope_sha256=ready["scope_sha256"],original_before_freeze=original,
            original=P.pin(kit/"guard"/("sample-"+"d"*32+".json"),"e"*64),
            readable=P.pin(kit/"guard-proof-readable/sample.json","e"*64),original_identity=dict(original,mode=0o400),
            readable_identity=dict(original,inode=3,gid=1000,mode=0o440),original_directory_unchanged=True,
            publication_authorized=False)
        F.G.validate_transport(proof,kit,ready,ready["scope_sha256"])
        for path,x in ((("original_identity","mode"),0o600),(("readable_identity","inode"),2),
                       (("readable_identity","mode"),0o444),(("original","sha256"),"f"*64),
                       (("readable","path"),"/tmp/copied"),(("producer_pid",),110)):
            self.reject(F.G.validate_transport,mutate(proof,path,x),kit,ready,ready["scope_sha256"])


if __name__=="__main__":
    unittest.main()
