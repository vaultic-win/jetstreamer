"""Read-only checks for source, recorded control metadata and build bindings.

No command vectors, live status calls, replay paths or archive contents are used.
"""
import copy
import hashlib
import json
import runpy
import stat
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/"qualification.py"))
STORED=json.loads((HERE/"qualification-plan.json").read_bytes())
PLAN=json.loads(json.dumps(STORED).replace(STORED["checkout"],str(Q["ROOT"])))
PINS=json.loads((HERE/"src/custody.json").read_bytes())
UNIT="horizon-qualify-256-singleton-v1.service"
IID="fe06200f82074fc38ef370999d6024dd"
BOOT="6d947943ee2d44eaa0b5bf86f46c9f1f"
TIMER="9b1685f1622d46d0b4d914748aa9438b"
ROOT="/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1"
FP="7ce2b88baf51e71773090e4616401ac9c64c678570ee8aede7e617c0401814a3"
BOOT_HASH="4ZsAGhNebPhgWuUjYNuW13gXAAW95aRqiM6DuoVP5csd"
END_HASH="9yxqpp3MD7N824iWhYHRW3UqAA1ZtnRqQznyZcXdm7aR"


def bound(key):
    return {k:PINS[key][k] for k in ("path","sha256")}


def read_controls():
    data={}
    assert len(PINS)==16
    assert hashlib.sha256((HERE/"src/custody.json").read_bytes()).hexdigest()=="12f232418905683cc2e40b461e5528e3196ccdd26b43085c0513155c96fc5b59"
    for key,pin in PINS.items():
        path=Path(pin["path"])
        assert path.is_relative_to("/var/lib/jetstreamer") and path.resolve(strict=True)==path
        mode=0o600 if key in {"first_guard","active_guard"} else 0o444 if key in {"token","manifest"} else 0o400
        assert pin["mode"]==mode
        before=path.lstat()
        assert stat.S_ISREG(before.st_mode)
        assert (before.st_uid,before.st_gid,before.st_nlink,stat.S_IMODE(before.st_mode))==(0,0,1,mode)
        assert before.st_size==pin["length"]<=128*1024
        body=path.read_bytes()
        after=path.lstat()
        assert (before.st_dev,before.st_ino,before.st_size,before.st_ctime_ns,before.st_mtime_ns)==(
            after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns,after.st_mtime_ns)
        assert hashlib.sha256(body).hexdigest()==pin["sha256"]
        data[key]=json.loads(body)
    return data


def validate(doc):
    for k in ("registration","admission","profile","inputs","progress","preparation"):
        assert doc[k]["epoch"]==256 and doc[k]["publication_authorized"] is False
    links={
        "registration":{n:n for n in ("profile","admission","handoff","active_guard")},
        "token":{n:n for n in ("admission","first_guard","guard_plan")},
        "admission":{"profile":"profile","roster":"roster"},
        "handoff":{"guard_plan":"guard_plan","admission":"admission","launch_token":"token"},
        "profile":{"inputs":"inputs","static_guard_plan":"static_guard_plan"},
        "inputs":{"manifest":"manifest"},
        "progress":{n:n for n in ("registration","admission","active_guard")},
        "preparation":{"guard_plan":"static_guard_plan",**{n:n for n in ("inputs","profile","namespace","guard_validation")}},
        "namespace":{"profile":"profile"},
    }
    for name,refs in links.items():
        for key,target in refs.items():
            assert doc[name][key]==bound(target),f"{name}/{key}"
    assert doc["registration"]["main_pid"]==122089 and doc["registration"]["run_root"]==ROOT
    assert doc["registration"]["worker"]==doc["inputs"]["worker"]
    for k in ("registration","token","guard_plan","handoff"):
        assert doc[k]["invocation_id"]==IID
        assert doc[k]["producer" if k=="handoff" else "unit"]==UNIT
    assert doc["token"]["guard_timer_invocation"]==TIMER
    assert doc["admission"]["boot_id"].replace("-","")==BOOT
    assert doc["admission"]["guard_minimum_free_bytes"]==doc["guard_plan"]["minimum_free_bytes"]==460213682176
    assert doc["guard_plan"]["maximum_root_physical_bytes"]==514359320727
    for name,pid,state,sub in (("first_guard",0,"activating","start-pre"),("active_guard",122089,"active","running")):
        s=doc[name]; p=s["producer"]
        assert (p["active"],p["sub"],p["pid"],p["restarts"],p["result"])==(state,sub,pid,0,"success")
        assert s["producer_invocation_id"]==p["invocation_id"]==IID
        assert s["trip_reason"] is s["root_physical_observation_error"] is s["worker_observation_error"] is None
        assert s["plan_sha256"]==PINS["guard_plan"]["sha256"] and s["plan"]==PINS["guard_plan"]["path"]
        assert s["guard_sha256"]==doc["profile"]["guard"]["sha256"] and s["producer_stop_enabled"] is True
    profile=doc["profile"]; inputs=doc["inputs"]
    assert profile["argv"]==[inputs["node"]["path"],"256",ROOT+"/output","--verify","--root-checkpoint-cohort",
        "--cohort-manifest="+PINS["manifest"]["path"],"--cohort-manifest-fingerprint=sha256:"+FP,
        f"--snapshot-archive={ROOT}/input/snapshot-110591110-{BOOT_HASH}.tar.zst"]
    assert profile["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"]==ROOT+"/state"
    assert profile["guard_unit"]=="horizon-256-singleton-protective-v1.service"
    assert inputs["replay_node_source"]=="ea85e6b9eed120c3f13a80f5407e21bddb369c17"
    assert inputs["manifest_fingerprint"]==doc["manifest"]["manifest_fingerprint"]=="sha256:"+FP
    epoch,=[e for e in doc["manifest"]["manifest"]["epochs"] if e["epoch"]==256]
    end,=epoch["post_bootstrap_root_checkpoints"]
    assert epoch["verification_cohort"]==dict(first_epoch=256,last_epoch=256)
    assert (epoch["bootstrap"]["accounts_hash"],epoch["bootstrap"]["slot"],epoch["bootstrap"]["generation"])==(
        BOOT_HASH,110591110,1639314144411280)
    assert inputs["bootstrap"]["generation"]==epoch["bootstrap"]["generation"]
    for entry in (end,inputs["terminal_checkpoint"]):
        assert (entry["accounts_hash"],entry["slot"],entry["generation"])==(END_HASH,111022650,1639566907008841)
    samples=doc["progress"]["first_native_samples"]
    assert [s["slot"] for s in samples]==[110592038,110592050]
    for sample in samples:
        row=sample["journal"]
        assert (row["_BOOT_ID"],row["_SYSTEMD_UNIT"],row["_PID"],row["_SYSTEMD_INVOCATION_ID"])==(BOOT,UNIT,"122089",IID)
        assert f'progress slot {sample["slot"]}/111023999 ' in row["MESSAGE"]
    assert samples[-1]["journal"]["__MONOTONIC_TIMESTAMP"]=="13723269799"
    assert samples[-1]["journal"]["__REALTIME_TIMESTAMP"]=="1796883109138048"


def b58(s):
    n=0
    for c in s:
        n=n*58+"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".index(c)
    return list(n.to_bytes(32,"big"))


class MetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read_controls()

    def test_actual_16_controls(self):
        validate(self.doc)
        self.assertEqual(sum(spec["length"] for spec in PINS.values()),74934)

    def test_bound_controls_reject_independent_mutations(self):
        for doc,key,value in [
            ("registration","unit","other"),("registration","main_pid",2),("admission","boot_id","f"*32),
            ("active_guard","plan_sha256","changed"),("first_guard","trip_reason","failed"),
            ("token","guard_timer_invocation",IID),("token","admission",{}),("profile","guard_unit",UNIT),
            ("guard_plan","maximum_root_physical_bytes",0),("admission","guard_minimum_free_bytes",1),
            ("inputs","manifest_fingerprint","wrong"),("manifest","manifest_fingerprint","other"),
            ("handoff","launch_token",{}),("progress","registration",{}),("inputs","publication_authorized",True)]:
            with self.subTest(doc=doc,key=key),self.assertRaises(AssertionError):
                changed=copy.deepcopy(self.doc);changed[doc][key]=value
                validate(changed)

    def test_receipt_layout_is_not_the_epoch263_root_override(self):
        dest=hashlib.sha256(f"{ROOT}/output".encode()).hexdigest()
        self.assertEqual(dest,"e87d3309e8955a50c10dd582a942fdf1f28aee684707a7df42252f420c3d9c42")
        self.assertIn('.join("state")',(HERE/"src/native.rs").read_text())
        self.assertIn(f"destination-{dest}",(HERE/"src/tests.rs").read_text())

    def test_producer_context_order_oracle(self):
        def summary(slot,accounts):
            return dict(slot=slot,bank_hash=[7]*32,accounts_hash=accounts,last_blockhash=[8]*32,capitalization=100,
                        transaction_count=10,tick_height=22,slot_complete=True,write_count=99,next_write_version=1000)
        data=dict(schema="jetstreamer-root-checkpoint-gate-context-v1",manifest_fingerprint=list(bytes.fromhex(FP)),
            epochs=[256],gate=dict(kind="sealed-root-checkpoint-cohort",version=1,
            verified_manifest_checkpoints=[dict(slot=111022650,accounts_hash=b58(END_HASH))],
            members=[dict(epoch=256,bootstrap=summary(110591110,b58(BOOT_HASH)),terminal=summary(111023997,[9]*32))]))
        raw=json.dumps(data,separators=(",",":")).encode()
        self.assertEqual(len(raw),1328)
        self.assertIn(hashlib.sha256(raw).hexdigest(),(HERE/"src/tests.rs").read_text())

    def test_exact_plan_and_dependency_union(self):
        actual=Q["plan"](Q["DEFAULT_OUT"])
        self.assertEqual(PLAN,actual)
        self.assertEqual(len(PLAN["source_hashes"]),18)
        self.assertEqual(len(PLAN["locked_registry_packages"]),25)
        commands=PLAN["compiler_commands"]
        self.assertEqual(len(commands),4)
        self.assertEqual([len(c[c.index("-L"):]) for c in commands],[14]*4)
        self.assertTrue(all(c[c.index("-L"):]==commands[0][commands[0].index("-L"):] for c in commands))
        self.assertTrue(all(c.count("--extern")==6 for c in commands))
        self.assertEqual([len(PLAN["normal_tests"][b]["must_pass"]) for b in Q["BINS"]],[7,12])
        self.assertEqual(len(PLAN["additional_exact_tests"]),2)

    def test_target_relocation_changes_only_destinations(self):
        old=str(Q["DEFAULT_OUT"])
        alternative=Path("/tmp/unused-metadata-test-only")
        other=Q["plan"](alternative)
        self.assertEqual(json.loads(json.dumps(PLAN).replace(old,str(alternative))),other)
        for path in [Path("relative"),Path("/tmp/fake,dir"),Path("/unsafe/../dir")]:
            with self.assertRaises(AssertionError):Q["plan"](path)

    def test_hold_and_action_boundaries(self):
        manager=(HERE/"src/manager.rs").read_text()
        action=(HERE/"src/handoff.rs").read_text()
        archive=(HERE/"src/native.rs").read_text()
        self.assertEqual(manager.count('["stop", TIMER]'),1)
        self.assertNotIn('["stop", PRODUCER]',manager)
        self.assertNotIn('["stop", GUARD]',manager)
        self.assertIn("libc::RENAME_NOREPLACE",action)
        self.assertIn("open_bound(&archive, libc::O_PATH)",archive)
        self.assertNotIn("read_bound(&archive",archive)
        self.assertNotIn("remove_file(",action+archive+manager)
        self.assertLess(action.index("unchanged(&dest"),action.index("manager::stop_original_timer()"))
        self.assertLess(action.rindex("unchanged(&dest"),action.index("publish(&directory"))
        self.assertLess(action.index("manager::events()?;",action.index("pub(super) fn run")),action.index("Destination::bind()"))

    def test_pins_match_production_literals(self):
        code="\n".join((HERE/f"src/{f}.rs").read_text() for f in ("main","custody","manager"))
        exact=[UNIT,IID,BOOT,TIMER,ROOT,FP,BOOT_HASH,END_HASH,self.doc["inputs"]["node"]["path"],
            self.doc["inputs"]["worker"]["path"],self.doc["inputs"]["worker"]["sha256"],
            self.doc["inputs"]["node"]["sha256"],self.doc["profile"]["guard"]["sha256"]]
        for value in exact:
            self.assertIn(value,code)
        for number in [122089,110591110,111022650,111023999,1639314144411280,1639566907008841,460213682176,514359320727,
                       13723269799,1796883109138048]:
            self.assertIn(str(number),code.replace("_",""))


if __name__=="__main__":
    assert __debug__
    unittest.main(verbosity=2)
