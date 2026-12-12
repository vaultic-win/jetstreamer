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
UNIT="horizon-qualify-253-singleton-v1.service"
IID="00e28e2e5b2448018371d93079d949c9"
BOOT="6d947943ee2d44eaa0b5bf86f46c9f1f"
TIMER="7aa6999a69fc4eaaae43ab687ae9437a"
ROOT="/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1"
FP="7ce2b88baf51e71773090e4616401ac9c64c678570ee8aede7e617c0401814a3"
BOOT_HASH="CVotk65WwvXrTNwtEwifysnmTKU5SR4rkvnPvKyq8fNQ"
END_HASH="7EGrk6PbFbfESkcdSVbkMAjKBjKDStxL6EeQsTv2icQo"


def bound(key):
    return {k:PINS[key][k] for k in ("path","sha256")}


def read_controls():
    data={}
    assert len(PINS)==17
    assert hashlib.sha256((HERE/"src/custody.json").read_bytes()).hexdigest()=="1c0d78d8f751f96efaef3ff2ef357c76cc0967a7145e1383ca9df8f4729c5191"
    for key,pin in PINS.items():
        path=Path(pin["path"])
        assert path.is_relative_to("/var/lib/jetstreamer") and path.resolve(strict=True)==path
        mode=0o600 if key in {"first_guard","active_guard","progress_guard"} else 0o444 if key in {"token","manifest"} else 0o400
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
        assert doc[k]["epoch"]==253 and doc[k]["publication_authorized"] is False
    links={
        "registration":{n:n for n in ("profile","admission","handoff","active_guard")},
        "token":{n:n for n in ("admission","first_guard","guard_plan")},
        "admission":{"profile":"profile","roster":"roster"},
        "handoff":{"guard_plan":"guard_plan","admission":"admission","launch_token":"token"},
        "profile":{"inputs":"inputs","static_guard_plan":"static_guard_plan"},
        "inputs":{"manifest":"manifest"},
        "progress":{"registration":"registration","admission":"admission","active_guard":"progress_guard"},
        "preparation":{"guard_plan":"static_guard_plan",**{n:n for n in ("inputs","profile","namespace","guard_validation")}},
        "namespace":{"profile":"profile"},
    }
    for name,refs in links.items():
        for key,target in refs.items():
            assert doc[name][key]==bound(target),f"{name}/{key}"
    assert doc["registration"]["main_pid"]==143455 and doc["registration"]["run_root"]==ROOT
    assert doc["registration"]["worker"]==doc["inputs"]["worker"]
    for k in ("registration","token","guard_plan","handoff"):
        assert doc[k]["invocation_id"]==IID
        assert doc[k]["producer" if k=="handoff" else "unit"]==UNIT
    assert doc["token"]["guard_timer_invocation"]==TIMER
    assert doc["admission"]["boot_id"].replace("-","")==BOOT
    assert doc["admission"]["guard_minimum_free_bytes"]==doc["guard_plan"]["minimum_free_bytes"]==792279445655
    assert doc["guard_plan"]["maximum_root_physical_bytes"]==506191984640
    for name,pid,state,sub in (("first_guard",0,"activating","start-pre"),("active_guard",143455,"active","running"),("progress_guard",143455,"active","running")):
        s=doc[name]; p=s["producer"]
        assert PINS[name]["path"].endswith("/sample-"+s["guard_invocation_id"]+".json")
        assert (p["active"],p["sub"],p["pid"],p["restarts"],p["result"])==(state,sub,pid,0,"success")
        assert s["producer_invocation_id"]==p["invocation_id"]==IID
        assert s["trip_reason"] is s["root_physical_observation_error"] is s["worker_observation_error"] is None
        assert s["plan_sha256"]==PINS["guard_plan"]["sha256"] and s["plan"]==PINS["guard_plan"]["path"]
        assert s["guard_sha256"]==doc["profile"]["guard"]["sha256"] and s["producer_stop_enabled"] is True
    profile=doc["profile"]; inputs=doc["inputs"]
    assert profile["argv"]==[inputs["node"]["path"],"253",ROOT+"/output","--verify","--root-checkpoint-cohort",
        "--cohort-manifest="+PINS["manifest"]["path"],"--cohort-manifest-fingerprint=sha256:"+FP,
        f"--snapshot-archive={ROOT}/input/snapshot-109294896-{BOOT_HASH}.tar.zst"]
    assert profile["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"]==ROOT+"/state"
    assert profile["guard_unit"]=="horizon-253-singleton-protective-v1"
    assert profile["schema"]=="foundation-epoch253-full-runtime-profile-v1"
    assert profile["properties"]["AllowedCPUs"]=="8-15" and profile["properties"]["MemoryMax"]=="128000000000"
    assert inputs["readonly_bindings"] == profile["readonly_bindings"]
    bindings=doc["namespace"]["bindings"]
    assert len(bindings)==len(inputs["readonly_bindings"])==4
    for actual,source in zip(bindings,inputs["readonly_bindings"]):
        assert actual["mount_read_only"] is True
        assert all(actual[key]==source[key] for key in ("device","inode","bytes","destination"))
    assert inputs["slot_ranges_override"] == {
        "path":profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST"],
        "sha256":profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"]}
    assert doc["manifest"]["manifest_fingerprint"]=="sha256:"+FP
    epoch,=[e for e in doc["manifest"]["manifest"]["epochs"] if e["epoch"]==253]
    end,=epoch["post_bootstrap_root_checkpoints"]
    assert epoch["verification_cohort"]==dict(first_epoch=253,last_epoch=253)
    assert (epoch["bootstrap"]["accounts_hash"],epoch["bootstrap"]["slot"],epoch["bootstrap"]["generation"])==(
        BOOT_HASH,109294896,1638564437434808)
    assert inputs["bootstrap"]["generation"]==epoch["bootstrap"]["generation"]
    for entry in (end,inputs["terminal_checkpoint"]):
        assert (entry["accounts_hash"],entry["slot"],entry["generation"])==(END_HASH,109727021,1638818595616653)
    samples=doc["progress"]["first_native_samples"]
    assert [s["slot"] for s in samples]==[109296056,109296085]
    for sample in samples:
        row=sample["journal"]
        assert (row["_BOOT_ID"],row["_SYSTEMD_UNIT"],row["_PID"],row["_SYSTEMD_INVOCATION_ID"])==(BOOT,UNIT,"143455",IID)
        assert f'progress slot {sample["slot"]}/109727999 ' in row["MESSAGE"]
    assert samples[-1]["journal"]["__MONOTONIC_TIMESTAMP"]=="15764904935"
    assert samples[-1]["journal"]["__REALTIME_TIMESTAMP"]=="1796885150773184"


def b58(s):
    n=0
    for c in s:
        n=n*58+"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".index(c)
    return list(n.to_bytes(32,"big"))


class MetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=read_controls()

    def test_actual_17_controls(self):
        validate(self.doc)
        self.assertEqual(sum(spec["length"] for spec in PINS.values()),81846)

    def test_bound_controls_reject_independent_mutations(self):
        for doc,key,value in [
            ("registration","unit","other"),("registration","main_pid",2),("admission","boot_id","f"*32),
            ("active_guard","plan_sha256","changed"),("first_guard","trip_reason","failed"),
            ("token","guard_timer_invocation",IID),("token","admission",{}),("profile","guard_unit",UNIT),
            ("guard_plan","maximum_root_physical_bytes",0),("admission","guard_minimum_free_bytes",1),
            ("inputs","slot_ranges_override",{}),("progress","active_guard",bound("active_guard")),
            ("progress_guard","guard_invocation_id",IID),("namespace","bindings",[]),("manifest","manifest_fingerprint","other"),
            ("handoff","launch_token",{}),("progress","registration",{}),("inputs","publication_authorized",True)]:
            with self.subTest(doc=doc,key=key),self.assertRaises(AssertionError):
                changed=copy.deepcopy(self.doc);changed[doc][key]=value
                validate(changed)

    def test_receipt_layout_is_not_the_epoch263_root_override(self):
        dest=hashlib.sha256(f"{ROOT}/output".encode()).hexdigest()
        self.assertEqual(dest,"c8de3599a2519b9bae725aebea8278aff68598f0413eaad67e689f610751a118")
        self.assertIn('.join("state")',(HERE/"src/native.rs").read_text())
        self.assertIn(f"destination-{dest}",(HERE/"src/tests.rs").read_text())

    def test_producer_context_order_oracle(self):
        def summary(slot,accounts):
            return dict(slot=slot,bank_hash=[7]*32,accounts_hash=accounts,last_blockhash=[8]*32,capitalization=100,
                        transaction_count=10,tick_height=22,slot_complete=True,write_count=99,next_write_version=1000)
        data=dict(schema="jetstreamer-root-checkpoint-gate-context-v1",manifest_fingerprint=list(bytes.fromhex(FP)),
            epochs=[253],gate=dict(kind="sealed-root-checkpoint-cohort",version=1,
            verified_manifest_checkpoints=[dict(slot=109727021,accounts_hash=b58(END_HASH))],
            members=[dict(epoch=253,bootstrap=summary(109294896,b58(BOOT_HASH)),terminal=summary(109727997,[9]*32))]))
        raw=json.dumps(data,separators=(",",":")).encode()
        self.assertEqual(len(raw),1332)
        self.assertIn(hashlib.sha256(raw).hexdigest(),(HERE/"src/tests.rs").read_text())

    def test_exact_plan_and_dependency_union(self):
        actual=Q["plan"](Q["DEFAULT_OUT"])
        self.assertEqual(PLAN,actual)
        self.assertEqual(len(PLAN["source_hashes"]),27)
        self.assertEqual(len(PLAN["locked_registry_packages"]),25)
        commands=PLAN["compiler_commands"]
        self.assertEqual(len(commands),6)
        self.assertEqual([len(c[c.index("-L"):]) for c in commands],[14]*6)
        self.assertTrue(all(c[c.index("-L"):]==commands[0][commands[0].index("-L"):] for c in commands))
        self.assertTrue(all(c.count("--extern")==6 for c in commands))
        self.assertEqual([len(PLAN["normal_tests"][b]["must_pass"]) for b in Q["BINS"]],[7,12,13])
        self.assertEqual(len(PLAN["additional_exact_tests"]),3)

    def test_retained_suites_and_static_command(self):
        donor=json.loads((Q["DONOR"]/"qualification-plan.json").read_bytes())
        donor=json.loads(json.dumps(donor).replace(donor["checkout"],PLAN["checkout"])
                         .replace(donor["output_directory"],PLAN["output_directory"]))
        self.assertEqual(donor["compiler_commands"],PLAN["compiler_commands"][:4])
        self.assertEqual(donor["static_command"],PLAN["donor_static_command"])
        for field in ("dependencies","compiler","prior_evidence","prior_cargo_profiles","locked_registry_packages"):
            self.assertEqual(donor[field],PLAN[field])
        for field in ("normal_tests","additional_exact_tests","source_hashes"):
            for key,value in donor[field].items():
                self.assertEqual(value,PLAN[field][key])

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
        for number in [143455,109294896,109727021,109727999,1638564437434808,1638818595616653,792279445655,506191984640,
                       15764904935,1796885150773184]:
            self.assertIn(str(number),code.replace("_",""))


if __name__=="__main__":
    assert __debug__
    unittest.main(verbosity=2)
