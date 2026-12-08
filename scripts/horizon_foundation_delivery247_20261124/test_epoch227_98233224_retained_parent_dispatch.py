"""Fixture checks for the retained epoch 227 worker-to-parent dispatch."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import epoch227_98233224_retained_parent_dispatch as parent
import epoch227_98233224_retained_worker_dispatch as worker
from test_epoch227_98233224_retained_worker_dispatch import owner, parse_cpus


class Receipts:
    def __init__(self):
        self.files = {}
        self.rows = {}
        self.live = {}

    def save(self, path, row):
        path = str(path)
        self.files[path] = {"path":path,"sha256":f"{len(self.files)+1:064x}"}
        self.rows[path] = row
        return self.files[path]

    def ref(self, path):
        return self.files[str(path)]

    def bound(self, ref):
        assert self.ref(ref["path"]) == ref
        return self.rows[ref["path"]]

    def props(self, unit, fields=None):
        if fields == "ExecStart":
            return {"ExecStart":f"{{ argv[]=/usr/bin/python3 -IB {worker.STATE296}/build.py ; }}"}
        return self.live[unit]


class WorkerReady(Receipts):
    def __init__(self):
        super().__init__()
        self.common = vars(worker)
        self.fileset = {key:self.save(parent.KIT/key,{}) for key in worker.DIGESTS}
        self.resources = {"cpu_list":worker.CPU_LIST,"siblings":"76-79","memory_bytes":worker.RAM,
                          "swap_bytes":0,"tmpfs_bytes":8<<30,"home_bytes":worker.HOME,
                          "timeout_seconds":parent.RUNTIME}
        self.rows[str(parent.KIT/"parent-recipe.json")]["stage_resources"] = self.resources
        grant = self.save(parent.KIT/"admission.json",{
            "schema":worker.ADMISSION,"inputs":self.fileset,"unit":worker.UNIT,"revision":worker.REVISION,
        })
        prior = self.save(parent.KIT/"launch.json",{
            "admission":grant,"owner":owner(worker.UNIT,worker.CPU_LIST,worker.RAM),
        })
        self.acceptance = {
            "schema":worker.ACCEPTED,"revision":worker.REVISION,"feature":worker.FEATURE,
            "source_archive":self.fileset["source.tar"],"checkpoint_names":self.fileset["epoch-hashes.txt"],
            "launch":prior,"invocation_id":"a"*32,"tests_passed":3,"pid1_success_cursor":"pid1-cursor",
            "worker":self.save(parent.KIT/"output"/worker.WORKER,{}),
            "build_log":self.save(parent.KIT/"output/build.log",{}),
            "publication_authorized":False,"replay_admitted":False,
        }
        self.accepted = self.save(parent.KIT/"worker-acceptance.json",self.acceptance)
        self.ready = {
            "schema":"foundation-epoch227-98233224-retained-parent-ready-v1",
            "unit":parent.UNIT,"revision":worker.REVISION,"feature":worker.FEATURE,
            "stage":str(parent.KIT/"parent-output"),"resources":self.resources,
            "recipe":self.fileset["parent-recipe.json"],"builder":self.fileset["parent-build.py"],
            "source_scope":self.fileset["source-scope.json"],"checkpoint_names":self.fileset["epoch-hashes.txt"],
            "worker_acceptance":self.accepted,"parent_admitted":False,"replay_admitted":False,
            "publication_authorized":False,
        }
        self.ref_ready = self.save(parent.KIT/"parent-ready.json",self.ready)
        self.calls = []
        self.cursor = "pid1-cursor"

    def closed(self, unit, iid):
        self.calls.append((unit,iid))
        return {},self.cursor

    def ops(self):
        return {"ref":self.ref,"bound":self.bound,"closed":self.closed}


class PrefixPeer(Receipts):
    def __init__(self):
        super().__init__()
        self.roster = {"completion":{"path":"/same/standing/completion.json","sha256":"2"*64},
                       "capacity":{"guard_floor_bytes":4<<40}}
        src = worker.STATE296
        self.terms = {
            "schema":"foundation-epoch296-long-prefix-linked-build-admission-v1",
            "recipe":self.save(src/"recipe.json",{"revision":"merged"}),
            "revision":"merged","builder":self.save(src/"build.py",{}),
            "release":self.save(worker.RELEASE,{}),"census":self.save(src/"census.json",copy.deepcopy(self.roster)),
            "cpus":[28,29],"memory_bytes":32<<30,"home_bytes":512<<20,"scratch_bytes":4<<30,
            "admission_issued":True,"publication_authorized":False,
        }
        host = owner(worker.COMPILE296,"28-29",32<<30)
        self.live[worker.COMPILE296] = copy.deepcopy(host)
        self.launch = self.save(src/"launch.json",{"owner":host,"admission":self.save(src/"admission.json",self.terms)})

    def support(self, units):
        return worker.prefix_build_support({"ref":self.ref,"bound":self.bound,"props":self.props},self.roster,units)


class ParentDispatchTests(unittest.TestCase):
    def test_requires_clean_worker_pid1_drain_and_exact_parent_handoff(self):
        fixture = WorkerReady()
        self.assertEqual(parent.worker_inputs(fixture.ops(),fixture.common,fixture.fileset),
                         (fixture.ref_ready,fixture.ready))
        self.assertEqual(fixture.calls,[(worker.UNIT,"a"*32)])
        fixture.cursor = "foreign-cursor"
        with self.assertRaises(worker.Waiting):
            parent.worker_inputs(fixture.ops(),fixture.common,fixture.fileset)

    def test_refuses_stale_worker_or_altered_parent_terms(self):
        for changed in ("invocation","worker","recipe","terms"):
            fixture = WorkerReady()
            if changed == "invocation":
                fixture.acceptance["invocation_id"] = "b"*32
            if changed == "worker":
                fixture.acceptance["worker"] = {"path":"/foreign","sha256":"f"*64}
            if changed == "recipe":
                fixture.ready["recipe"] = {"path":"/foreign","sha256":"f"*64}
            if changed == "terms":
                fixture.ready["resources"] = {"timeout_seconds":1000}
            with self.subTest(changed=changed),self.assertRaises(worker.Waiting):
                parent.worker_inputs(fixture.ops(),fixture.common,fixture.fileset)

    def test_296_compiler_cofits_with_exact_charge_or_waits_for_its_grant(self):
        fixture = PrefixPeer()
        with self.assertRaises(worker.Waiting):
            fixture.support({worker.DISPATCH296})
        support = fixture.support({worker.COMPILE296})
        self.assertEqual(support[worker.COMPILE296]["receipt"],fixture.launch)
        self.assertEqual(support[worker.COMPILE296]["disk_bytes"],512<<20)
        self.assertEqual(support[worker.COMPILE296]["owner"]["MemoryMax"],str(32<<30))
        cap = {"available_disk_bytes":1<<40,"required_disk_bytes":1<<39,
               "host_total_memory_bytes":1<<40,"required_hard_memory_bytes":1<<39,
               "available_memory_bytes":1<<40,"required_remaining_memory_bytes":1<<39}
        margin = worker.protected_fit(cap,1<<40,support,1<<40)
        self.assertEqual(margin["home"],(1<<39)-worker.HOME-(512<<20))
        self.assertEqual(margin["hard_ram"],(1<<39)-worker.RAM-(32<<30))

    def test_296_foreign_launch_owner_floor_and_sample_refuse(self):
        for changed in ("owner","bytes","sample","memory","receipt","floor"):
            fixture = PrefixPeer()
            if changed == "owner":
                fixture.live[worker.COMPILE296]["InvocationID"] = "c"*32
            if changed == "bytes":
                fixture.terms["home_bytes"] = 0
            if changed == "sample":
                fixture.roster["completion"] = {"path":"/foreign"}
            if changed == "memory":
                fixture.terms["memory_bytes"] = 0
            if changed == "floor":
                fixture.roster["capacity"]["guard_floor_bytes"] += 1
            if changed == "receipt":
                fixture.bound(fixture.launch)["admission"] = {"path":"/foreign"}
            with self.subTest(changed=changed),self.assertRaises(worker.Waiting):
                fixture.support({worker.COMPILE296})

    def test_parent_admission_prices_both_guards_and_live_296(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"parent-output").mkdir()
            (root/"cycle.lock").touch()
            quote = {"path":str(root/"fitted/roster.json"),"sha256":"1"*64}
            cap = {"available_disk_bytes":2<<30,"required_disk_bytes":0,
                   "host_total_memory_bytes":1<<40,"required_hard_memory_bytes":0,
                   "available_memory_bytes":1<<40,"required_remaining_memory_bytes":0,
                   "fits":True,"protected_226_suffix_state":"verified-closed"}
            roster = {"completion":{"path":"/accepted/completion.json","sha256":"2"*64},
                      "admission_issued":False,"publication_authorized":False,
                      "recorded_unix_seconds":time.time(),"filesystem_device":root.stat().st_dev,
                      "capacity":cap,"periodic_guards":{"231":{"timer":"guard231.timer"},"264":{"timer":"guard264.timer"}}}
            ready = {"stage":str(root/"parent-output"),"revision":worker.REVISION,"resources":{},
                     "recipe":{},"builder":{"path":str(root/"parent-build.py")},"worker_acceptance":{}}
            sealed = {}
            issued = []
            cofit = PrefixPeer().support({worker.COMPILE296})
            parent_owner = owner(parent.UNIT,worker.CPU_LIST,worker.RAM)
            def props(unit, fields=None):
                self.assertEqual(unit,parent.UNIT)
                if fields == "LoadState,ActiveState,Job":
                    return {"LoadState":"not-found","ActiveState":"inactive","Job":""}
                if fields == "ExecStart":
                    return {"ExecStart":"{ argv[]="+" ".join(issued[-1][-6:])+" ; }"}
                return parent_owner
            def seal(path, body):
                sealed[path.name] = body
                return {"path":str(path),"sha256":"3"*64}
            def command(*parts):
                assert "parent-admission.json" in sealed
                issued.append(parts)
            ops = {"ref":lambda _p:quote,"bound":lambda _r:roster,"props":props,"run":command,
                   "seal":seal,"CONTROL":root,"cpus":parse_cpus}
            common = vars(worker) | {"window":lambda *_a:({"InvocationID":"standing"},1),
                                     "live_support":lambda *_a:cofit,"check_cpus":lambda *_a:None}
            peer = {"standing_sample":lambda *_a:({},{}),"protected":lambda *_a:({},{"231":{},"264":{}})}
            ready_ref = {"path":"/sealed/parent-ready","sha256":"4"*64}
            with patch.multiple(parent,KIT=root,BASE=root),                     patch.object(parent,"worker_inputs",return_value=(ready_ref,ready)),                     patch.object(parent.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=json.dumps(quote),stderr="")):
                done = parent.admit(ops,common,peer,({},{"roster":{"path":"native"}},{}),ready_ref,ready)
            self.assertTrue(done["path"].endswith("parent-launch.json"))
            self.assertEqual(set(sealed["parent-admission.json"]["guards"]),{"231","264"})
            self.assertEqual(sealed["parent-admission.json"]["support"],cofit)
            self.assertEqual(sealed["parent-admission.json"]["ready"],ready_ref)
            self.assertEqual(len(issued),1)
            self.assertIn("--property=RuntimeMaxSec=540",issued[0])


if __name__ == "__main__":
    unittest.main()
