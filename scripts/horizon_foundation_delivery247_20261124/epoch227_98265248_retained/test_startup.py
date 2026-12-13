"""Offline policy and sealed metadata tests. No service, binary, payload, timer or process access."""
import ast
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "epoch227_98257605_retained"
C = runpy.run_path(str(HERE / "contract.py"))
E, G, M = C["E"], C["C"], C["M"]
pin, bound = C["pin"], C["bound"]
ctl = runpy.run_path(str(HERE/"startup-controller.py"))
support = runpy.run_path(str(HERE/"fixture_support.py"))
prepare = runpy.run_path(str(HERE/"prepare_startup.py"))


class TestStartup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.prior,cls.old=C["metadata"]()
        cls.inputs=(cls.p,bound(C["NAMESPACE"]),bound(cls.p["namespace_scope"]),bound(C["EOF"]),bound(cls.p["source"]))
        cls.history=(cls.p,cls.prior,cls.old,*[bound(cls.prior[k]) for k in
            ("full","full_drain","strict","strict_drain","strict_result","collector_closure")])

    def reject(self,func,args,changes):
        for index,path,value in changes:
            with self.subTest(index=index,path=path,value=value),self.assertRaises(AssertionError):
                modified=deepcopy(args)
                cur=modified[index]
                parts=path.split("/")
                for part in parts[:-1]:
                    cur=cur[int(part) if isinstance(cur,list) else part]
                cur[int(parts[-1]) if isinstance(cur,list) else parts[-1]]=value
                func(*modified)

    def test_actual_scope(self):
        C["namespace_fields"](*self.inputs)
        self.assertEqual(self.inputs[1]["kernel_worker_execve_errno"],"EACCES")
        self.assertEqual(self.inputs[3]["stdin_bytes_sent"],0)
        self.assertTrue(self.inputs[3]["worker_started"])
        self.assertFalse(self.inputs[3]["replay_requested"])
        for i in range(7):
            for k in ("source","target","stamp"):
                self.reject(C["namespace_fields"],self.inputs,[(0,f"inputs/{i}/{k}",None)])

    def test_negative_scope(self):
        self.reject(C["namespace_fields"],self.inputs,[
            (0,"worker_copy_proof",{}),(0,"namespace_qualified",False),(0,"strict_overlap_verified",True),
            (0,"translation_authorized",True),(1,"kernel_worker_execve_errno","ENOENT"),
            (1,"bootstrap_copy_completed_before_denial",False),(1,"worker_started",True),(1,"producer_drained",False),
            (2,"expected_capability/terminal_slot",98257605),(2,"environment",{}),(2,"bindings/2/sha256","unbound"),
            (3,"worker_started",False),(3,"stdin_bytes_sent",1),(3,"stdin_bytes_sent",False),
            (3,"guard_drained",False),(3,"initialize_request_sent",True),(3,"bank_witness",True),
            (3,"producer/InvocationID",None),(3,"negative_fixture",{}),(3,"parent_drain",None),
            (4,"strict/blocks",40000),(4,"full/skips",2000),(4,"previous_raw_start",112106315547),
            (4,"previous_raw_end",112232703400),(4,"new_segment/terminal_blockhash","changed")])

    def test_all_checkpoints(self):
        for slot in C["CHECKPOINTS"]:
            for field in C["FIELDS"]:
                self.reject(C["namespace_fields"],self.inputs,[(4,f"observed_checkpoints/{slot}/{field}",None)])

    def test_predecessor(self):
        C["predecessor"](*self.history)
        self.reject(C["predecessor"],self.history,[
            (1,"original_unit_succeeded",True),(1,"terminal_raw_next_write_version",0),
            (2,"bootstrap/inode",0),(3,"full_poh_verified",False),(4,"verifier_drained",False),
            (5,"failed_invocation",self.history[5]["verifier_invocation"]),(5,"original_unit_succeeded",True),
            (6,"original_unit_succeeded",True),(6,"pid1_success_cursor",""),
            (7,"normalization_authorized",True),(7,"successor_terminal",{}),(8,"verification",{}),
            (8,"worker_invocation","unrelated")])

    def test_profile(self):
        # Placeholders stand for pending guard results only in this in-memory type check.
        draft=C["profile_draft"](self.p,self.prior,self.old,None,None)
        self.assertEqual(draft["producer_cpus"]+draft["guard_cpus"]+draft["controller_cpus"],[38,39,40,41,44,45])
        self.assertEqual(draft["excluded_siblings"],[102,103,104,105,108,109])
        self.assertEqual(draft["tmpfs_bytes"],160<<30)
        self.assertEqual(draft["archive_output_cap_bytes"],20<<30)
        self.assertEqual(draft["maximum_root_physical_bytes"],support["HOME"])
        self.assertEqual(draft["producer_memory_bytes"],208<<30)
        self.assertEqual(draft["inputs"],self.p["inputs"])
        self.assertEqual(draft["predecessor_strict_overlap"],self.prior["strict_result"])
        for key in ("publication_authorized","bank_witness","production_authorized","translation_authorized",
                    "strict_overlap_verified","launch_admitted"):
            self.assertIs(draft[key],False)

    def test_scope_extensions(self):
        method=bound(bound(bound(self.old["startup_fixture"])["fixture_fit"])["fixture_assets"])
        for name in ("epoch227_split_startup.py","epoch227_checkpoint_startup.py","fixture_support.py","startup-controller.py"):
            self.assertEqual(C["sha"]((OLD/name).read_bytes()),method[name])
        issuer=(HERE/"epoch227_split_startup.py").read_text()
        line="            '"+C["UNIT"]+"',\n"
        self.assertEqual(issuer.count(line),1)
        self.assertEqual(issuer.replace(line,""),(OLD/"epoch227_split_startup.py").read_text())
        runner=(HERE/"epoch227_checkpoint_startup.py").read_text()
        original=runner.replace('    "retained-98265248": 20 << 30,\n',"").replace(', "retained-98265248")',')')
        self.assertEqual(original,(OLD/"epoch227_checkpoint_startup.py").read_text())
        table=runpy.run_path(str(HERE/"epoch227_checkpoint_startup.py"))["CHECKPOINT_STORAGE"]
        self.assertEqual(table["retained-98265248"],20<<30)
        self.assertEqual(table["retained-98257605"],16<<30)
        self.assertEqual(support["UNIT"],C["UNIT"])
        self.assertEqual(support["ROOT"],C["ROOT"])
        self.assertEqual(support["GUARD"]+".timer",ctl["TIMER"])
        self.assertEqual(support["STATE"],C["FIXTURE"])
        self.assertEqual(support["SCRATCH"],160<<30)
        self.assertEqual(support["ASSETS"],ctl["DEPLOYED"])
        self.assertEqual(ctl["FIXTURE_CPUS"],{38,44})

    def test_held_exit(self):
        argv=support["inert_command"]()
        self.assertEqual(argv[:2],["/usr/bin/bash","-euc"])
        self.assertEqual(argv[-2:],[str(C["ROOT"]),str(C["FIXTURE"]/"startup")])
        script=argv[2]
        self.assertLess(script.index('historical-worker" 8'),script.index('output/finished'))
        self.assertLess(script.index('output/finished'),script.index("allow-exit.json"))
        self.assertIn('read -t 0.1 -u 7',script)
        self.assertIn('SECONDS < 45',script)
        for key in ("node","worker","bootstrap"):
            self.assertNotIn(self.p[key]["path"],script)
        start=(HERE/"startup-controller.py").read_text()
        sequence=['issuer.issue(', 'support["worker_sample"]', 'support["allow_exit"]',
                  'child.wait(timeout=25)', 'cursor = producer_drained', 'support["preserve"]']
        positions=[start.index(token) for token in sequence]
        self.assertEqual(positions,sorted(positions))
        stop=(HERE/"fixture_support.py").read_text().split("def allow_exit(",1)[1].split("def syncdir(",1)[0]
        sequence=['wait(lambda:', '    waiting_shell()\n','"stop",timer','wait(guard_drained','successful_samples(',
                  '    waiting_shell()\n    return document','"allow-exit.json"']
        positions=[stop.index(token) for token in sequence]
        self.assertEqual(positions,sorted(positions))
        self.assertNotIn("reset-failed",start+stop)

    def test_sizing(self):
        self.assertEqual(ctl["PRODUCER_RAM"]+ctl["GUARD_RAM"]+ctl["CONTROLLER_RAM"],2<<30)
        self.assertEqual(ctl["HOME"]+(128<<20),144<<20)
        self.assertEqual(ctl["RUNTIME"]+90,ctl["WINDOW"])
        settings=support["startup_settings"]()
        for prop in ("AllowedCPUs=38","CPUAffinity=38","MemorySwapMax=0","NoNewPrivileges=yes","User=1000","Group=1000"):
            self.assertIn("--property="+prop,settings)
        self.assertTrue(any("size=171798691840,nr_inodes=1048576" in line and "nodev,exec,noswap" in line for line in settings))
        self.assertNotIn("replay",str(support["inert_command"]()))

    def test_sealed_contract(self):
        for path in HERE.glob("*.py"):
            ast.parse(path.read_bytes())
        self.assertEqual(C["IMMUTABLE"],prepare["IMMUTABLE"])
        self.assertEqual(set(C["GUARD_FILES"]),set(C["GUARD_FILES"]) & set(G["PREPARED"]))
        self.assertEqual(C["PREREQS"]["sha256"],"dc6473232d654032b867aa5294d7a838a0dcea94d5b708ec1876ba5618f46639")
        self.assertEqual(len(G["TESTS"]),7)
        with self.assertRaises(AssertionError):
            C["guard_accepted"]("0"*64)

    def test_guard_receipt_parser_without_new_build(self):
        # Parser inputs exist in memory only. The actual accepted-build digest is required in both real modes.
        old=bound(G["METHOD"]["acceptance"])
        revision=old["source_revision"]
        invocation=old["inv"]
        ref=pin(Path("/offline-example"),"3"*64)
        recipe=G["recipe"](Path("/offline-example"),revision,ref)
        selected=[{"argv":argv,"output":"test "+argv[1]+" ... ok\n1 passed; 0 failed; 0 ignored"}
                  for argv in recipe["selected_test_commands"]]
        full=old["full_test_output"].replace("85 passed","87 passed")+"\n"+"".join("test "+n+" ... ok\n" for n in E["NEW_TESTS"])
        b=dict(schema="foundation-227-98265248-guard-compiler-result-v1",source_revision=revision,
            guard=pin(C["KIT"]/"output/guard","3"*64),tests_passed=True,invocation_id=invocation,
            recipe=ref,admission=ref,source_inputs=G["METHOD"]["source_hashes"],compiler=G["METHOD"]["compiler"],
            commands=G["commands"](),dependencies=G["METHOD"]["dependencies"],selected_tests=selected,full_test_output=full,
            source_hashes=G["METHOD"]["rendered_sha256"],prerequisites=C["PREREQS"],production_admitted=False,publication_authorized=False)
        a=dict(b,schema="foundation-227-98265248-guard-build-accepted-v1",source_publication=ref,cgroup_drained=True,
               launch=ref,pid1_success_cursor="test",inv=invocation)
        adm=dict(unit=G["UNIT"],roster_release=M["NATIVE"],recipe=ref,source_publication=ref)
        launch=dict(owner=dict(InvocationID=invocation),admission=ref,boot_id="test")
        drain=dict(launch=ref,invocation_id=invocation,cgroup_gone=True,pid1_success="test",
                   manager=dict(ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",Job=""),
                   pid1_events=[dict(__CURSOR="test",MESSAGE_ID="7ad2d189f7e94e70a38c781354912448",
                                     INVOCATION_ID=invocation,UNIT=G["UNIT"],_BOOT_ID="test")])
        # A common placeholder value must not alias mutations across deserialized rows.
        import json
        rows=json.loads(json.dumps([a,b,recipe,launch,drain,adm]))
        C["guard_fields"](*rows)
        self.reject(C["guard_fields"],rows,[
            (0,"guard/sha256","0"*64),(0,"inv","0"*32),(0,"selected_tests/5/output",""),
            (1,"full_test_output",""),(1,"selected_tests/6/output",""),(2,"cpus",[0,1]),(2,"commands/test/0",""),
            (3,"owner/InvocationID","0"*32),(4,"pid1_events/0/UNIT","foreign"),(4,"pid1_events/0/MESSAGE_ID",""),
            (4,"manager/ControlPID","1"),(4,"cgroup_gone",False),(5,"unit","other"),(5,"roster_release",{})])

    def test_real_231_release_without_live_query(self):
        # Only the pure parser is read from the Git object named by the V1 width operator.
        root=HERE.parents[2]
        script=HERE.parent/"epoch231_99958116_producer_width_v1/width_contract.py"
        parser=C["git"](root,"show","772209a1892d3e3b7d7dc97d1914966b93e26b32:"+str(script.relative_to(root)))
        self.assertEqual(C["sha"](parser),M["WIDTH"]["sha256"])
        reader={}
        exec(compile(parser,str(script),"exec"),reader)
        state=reader["STATE"]
        reg_ref=pin(state/"cadence-registration.json","7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8")
        doc=bound(reg_ref)
        self.assertEqual((doc["invocation_id"],doc["main_pid"],doc["process_start_ticks"]),("14166ff3fae64a5ebde694fc14d613bf",835932,26318912))
        w=bound(pin(state/"terminal-watcher.json","66c30a12ca89aacdb29bfa772ac0961019431afa611474752137eeffaed44aa9"))
        self.assertEqual(w["registration"],reg_ref)
        self.assertEqual(w["acceptance"],M["ACCEPTED"]["collector"])
        check=runpy.run_path(str(C["SRC"]/"capacity.py"))
        def fixture_reader(r):
            self.assertEqual(r,M["WIDTH"])
            return reader
        check["width231"].__globals__["verified"]=fixture_reader
        producer=check["width231"](doc,bound)
        self.assertEqual(producer["sha256"],"42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958")
        token=bound(doc["launch_token"])
        scope=bound(doc["startup_scope"])
        plan=bound(doc["guard_plan"])
        q=bound(bound(doc["admission"])["roster"])
        cfg=bound(bound(q["completion"])["configuration"])
        check["stages"](q,cfg,bound)
        # Model the two additional owner rows over the original quote. This cannot issue an admission.
        def item(name,props,pid,iid,ticks):
            return dict(process_start_ticks=ticks,systemd=dict(Id=name,ActiveState="active",
                AllowedCPUs=props["AllowedCPUs"],MainPID=str(pid),InvocationID=iid,
                ControlGroup="/system.slice/"+name,MemoryMax=str(props["MemoryMax"]),MemorySwapMax=str(props["MemorySwapMax"])))
        primary=item(doc["unit"],scope["properties"],doc["main_pid"],doc["invocation_id"],doc["process_start_ticks"])
        watcher=item(w["unit"],dict(AllowedCPUs="27",MemoryMax=2<<30,MemorySwapMax=0),w["watcher"]["MainPID"],w["watcher"]["InvocationID"],1)
        q["active_hourly_231_registration"]=reg_ref
        q["owners"].update({doc["unit"]:primary,w["unit"]:watcher})
        q["periodic_guards"]["231"]=dict(unit=scope["guard_unit"],timer=token["guard_timer"]["Id"],
            timer_invocation_id=token["guard_timer_invocation"],maximum_root_physical_bytes=plan["maximum_root_physical_bytes"],
            producer=primary["systemd"].copy())
        check["stages"](q,cfg,bound,reg_ref["sha256"])
        with self.assertRaises(AssertionError):
            check["stages"](q,cfg,bound,None)
        with self.assertRaises(AssertionError):
            check["stages"](q,cfg,bound,"1"*64)
        primary["process_start_ticks"]+=1
        with self.assertRaises(AssertionError):
            check["stages"](q,cfg,bound,reg_ref["sha256"])


if __name__=="__main__":
    unittest.main()
