"""Local fixtures for protected epoch 227 dispatch and receipt discontinuities."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import epoch227_98233224_retained_worker_dispatch as actor


def owner(unit, cpu, memory, iid="a" * 32):
    return {"Id":unit,"ActiveState":"active","AllowedCPUs":cpu,"MemoryMax":str(memory),
            "MemorySwapMax":"0","MainPID":"222","ControlGroup":f"/system.slice/{unit}","InvocationID":iid}


def parse_cpus(value):
    return {cpu for item in value.replace(" ",",").split(",") if item
            for bound in [item.split("-")] for cpu in range(int(bound[0]),int(bound[-1])+1)}


class ParentFixture:
    def __init__(self):
        root = actor.STATE230
        self.files = {}
        self.live = {}
        self.commands = {}
        def save(name, row):
            path = str(root/name)
            digest = f"{len(self.files)+1:064x}"
            binding = {"path":path,"sha256":digest}
            self.files[path] = (binding,row)
            return binding
        self.roster = {"completion":{"path":"/standing/completion.json","sha256":"a"*64},
                       "capacity":{"guard_floor_bytes":4 << 40}}
        self.parent = owner(actor.PARENT230,"56-57",28<<30)
        self.controller = owner(actor.DISPATCH230,"",512<<20,"b"*32)
        self.row = {
            "schema":"foundation-epoch230-99633916-retained-parent-build-admission-v1",
            "standing_completion":self.roster["completion"],"cpus":[56,57],"ram_bytes":28<<30,
            "home_bytes":256<<20,"guard_floor_bytes":4<<40,
            "replay_admitted":False,"publication_authorized":False,
            "recipe":save("recipe.json",{}),"actor":save("parent-build.py",{}),
            "worker_drain":save("verified-drain.json",{"pid1_success_cursor":"native","publication_authorized":False}),
            "support":{actor.DISPATCH230:{"owner":self.controller,"disk_bytes":0}},
        }
        self.admission = save("admission.json",self.row)
        self.launch = save("launch.json",{"admission":self.admission,"owner":self.parent})
        self.live = {actor.PARENT230:copy.deepcopy(self.parent),actor.DISPATCH230:copy.deepcopy(self.controller)}
        self.commands = {
            actor.PARENT230:f"/usr/bin/python3 -IB {root}/parent-build.py {root}/output",
            actor.DISPATCH230:f"/usr/bin/python3 -IB {root}/dispatch.py --dispatch",
        }
        self.ops = {"ref":self.ref,"bound":self.bound,"props":self.props}

    def ref(self,path):
        return self.files[str(path)][0]

    def bound(self,reference):
        exact,row = self.files[reference["path"]]
        assert reference == exact
        return row

    def props(self,unit,fields=None):
        return self.live[unit] if fields is None else {"ExecStart":"{ argv[]="+self.commands[unit]+" ; }"}


class WorkerDispatchTests(unittest.TestCase):
    def test_bounded_parent_support_charges_active_owner_and_controller(self):
        fixture = ParentFixture()
        support = actor.peer_parent_support(fixture.ops,fixture.roster,set(fixture.live))
        self.assertEqual(set(support),{actor.PARENT230,actor.DISPATCH230})
        self.assertEqual(support[actor.PARENT230]["disk_bytes"],256<<20)
        self.assertEqual(support[actor.PARENT230]["receipt"],fixture.launch)
        self.assertEqual(support[actor.DISPATCH230]["receipt"],fixture.admission)
        cap = {"available_disk_bytes":1<<40,"required_disk_bytes":1<<39,
               "host_total_memory_bytes":1<<40,"required_hard_memory_bytes":1<<39,
               "available_memory_bytes":1<<40,"required_remaining_memory_bytes":1<<39}
        fit = actor.protected_fit(cap,cap["available_disk_bytes"],support)
        self.assertEqual(fit["home"],(1<<39)-actor.HOME-(256<<20))
        self.assertEqual(fit["hard_ram"],(1<<39)-actor.RAM-(28<<30)-(512<<20))
        self.assertEqual(fit["live_ram"],fit["hard_ram"])

    def test_parent_restart_command_change_and_wrong_sample_refuse(self):
        for altered in ("invocation","command","sample","disk","guard"):
            fixture = ParentFixture()
            if altered == "invocation":
                fixture.live[actor.PARENT230]["InvocationID"] = "e"*32
            if altered == "command":
                fixture.commands[actor.PARENT230] += " --foreign"
            if altered == "sample":
                fixture.row["standing_completion"] = {"path":"/foreign"}
            if altered == "disk":
                fixture.row["home_bytes"] = 0
            if altered == "guard":
                fixture.row["guard_floor_bytes"] += 1
            with self.subTest(altered=altered),self.assertRaises(actor.Waiting):
                actor.peer_parent_support(fixture.ops,fixture.roster,set(fixture.live))

    def test_230_worker_or_unresolved_parent_controller_takes_priority(self):
        fixture = ParentFixture()
        for units in ({actor.WORKER230},{actor.DISPATCH_WORKER230},{actor.DISPATCH230}):
            with self.subTest(units=units),self.assertRaises(actor.Waiting):
                actor.peer_parent_support(fixture.ops,fixture.roster,units)

    def test_cores_and_smt_siblings_refuse_guards(self):
        for cpu in ("12","78"):
            with self.subTest(cpu=cpu),self.assertRaises(actor.Waiting):
                actor.check_cpus({"cpus":parse_cpus},{"231":{"AllowedCPUs":"0-5"}},
                                 {"231":{"AllowedCPUs":"8"},"264":{"AllowedCPUs":cpu}},{})

    def test_transcript_requires_all_three_tests_and_the_whole_binary_digest(self):
        sha = "c"*64
        text = "\n".join(f"test runtime::tests::{name} ... ok\ntest result: ok. 1 passed;" for name in actor.TESTS)
        valid = text + "\n" + sha + "  worker\n"
        self.assertEqual(actor.candidate_tests(valid,sha),3)
        for changed in (valid.replace(actor.TESTS[1],"other"),valid.replace(sha,"d"*64),valid + "garbage\n"):
            with self.assertRaises(ValueError):
                actor.candidate_tests(changed,sha)

    def test_fresh_admission_binds_both_guards_before_any_worker_command(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"output").mkdir()
            (root/"cycle.lock").touch()
            quote = {"path":str(root/"fitted/roster.json"),"sha256":"1"*64}
            cap = {"available_disk_bytes":1<<29,"required_disk_bytes":0,
                   "host_total_memory_bytes":1<<40,"required_hard_memory_bytes":0,
                   "available_memory_bytes":1<<40,"required_remaining_memory_bytes":0,
                   "fits":True,"protected_226_suffix_state":"verified-closed"}
            envelope = {"completion":{"path":"/accepted/completion.json","sha256":"2"*64},
                        "admission_issued":False,"publication_authorized":False,
                        "recorded_unix_seconds":time.time(),"filesystem_device":root.stat().st_dev,
                        "capacity":cap,"periodic_guards":{"231":{"timer":"guard231.timer"},"264":{"timer":"guard264.timer"}}}
            worker = owner(actor.UNIT,actor.CPU_LIST,actor.RAM)
            launch_argv = f"/usr/bin/bash {root}/worker-build.sh {root}/output"
            launch_seen = []
            sealed = {}
            guards = {"guard231.service":{"AllowedCPUs":"8"},"guard264.service":{"AllowedCPUs":"44"}}
            def props(unit,fields=None):
                self.assertEqual(unit,actor.UNIT)
                if fields == "LoadState,ActiveState,Job":
                    return {"LoadState":"not-found","ActiveState":"inactive","Job":""}
                if fields == "ExecStart":
                    return {"ExecStart":"{ argv[]="+launch_argv+" ; }"}
                return worker
            def seal(path,body):
                sealed[path.name] = body
                return {"path":str(path),"sha256":"3"*64}
            def launch(*command):
                self.assertIn("admission.json",sealed)
                launch_seen.append(command)
            ops = {"CONTROL":root,"ref":lambda _path:quote,"bound":lambda _ref:envelope,
                   "cpus":parse_cpus,"props":props,"run":launch,"seal":seal}
            peer = {"standing_sample":lambda *_args:({},{}),"protected":lambda *_args:({},guards)}
            files = {"worker-build.sh":{"path":str(root/"worker-build.sh"),"sha256":"4"*64}}
            with patch.multiple(actor,KIT=root,BASE=root),                     patch.object(actor,"window",return_value=({"InvocationID":"standing"},100)),                     patch.object(actor,"live_support",return_value={}),                     patch.object(actor,"check_cpus"),                     patch.object(actor.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=json.dumps(quote),stderr="")):
                report = actor.admit(ops,peer,({},{"roster":{"path":"native-collector"}},files))
            self.assertTrue(report["path"].endswith("launch.json"))
            self.assertEqual(set(sealed["admission.json"]["guards"]),{"231","264"})
            self.assertEqual(sealed["admission.json"]["census"],quote)
            self.assertEqual(len(launch_seen),1)
            self.assertIn("--property=AllowedCPUs=12-15",launch_seen[0])

    def test_parent_binding_keeps_the_exact_worker_and_requires_fresh_admission(self):
        worker_ref = {"path":"/worker-acceptance","sha256":"a"*64}
        files = {name:{"path":"/"+name,"sha256":"b"*64} for name in actor.DIGESTS}
        worker = {"schema":actor.ACCEPTED,"revision":actor.REVISION,"feature":actor.FEATURE,
                  "source_archive":files["source.tar"],"checkpoint_names":files["epoch-hashes.txt"],
                  "tests_passed":3,"pid1_success_cursor":"success","worker":{"path":"/worker","sha256":"c"*64}}
        result = actor.parent_ready({"bound":lambda _ref:worker,"ref":lambda _path:worker["worker"],
                                     "seal":lambda _path, row:row},worker_ref,files)
        self.assertEqual(result["worker_acceptance"],worker_ref)
        self.assertEqual(result["unit"],actor.PARENT)
        self.assertFalse(result["parent_admitted"])
        self.assertFalse(result["replay_admitted"])


if __name__ == "__main__":
    unittest.main()
