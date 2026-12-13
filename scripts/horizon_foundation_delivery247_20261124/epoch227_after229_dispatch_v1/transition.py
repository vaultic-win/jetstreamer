"""Prepare or replace one unused dispatcher while preserving its original worker and collector."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Assertions must be enabled")

HERE = Path(__file__).resolve().parent
ACTOR = "e6c1baa98823f83f79b51c5bb2a80129d106b3a657cff0a61fad1140404515bf"
if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("229","231"):
        raise SystemExit("Select the retained epoch 229 or 231 before the action")
    EPOCH = sys.argv.pop(1)
assert EPOCH in ("229","231")
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
BUILD = "234303882b99fc158a2116fb8dc0a64a6848e493"
RESTORED = "a2f2c89b7c148763ed006ca43e781592637176f1"
LAUNCH_SHA = "732f0358fb2a704039f8e75f9a72c732ab1b231b08df6c99cddfeaace5b5ae59"
PROTECTED_COUNT = {"229":22,"231":28}[EPOCH]
SYSTEM = Path("/run/systemd/system")
STAGES=Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-replay-build-dec13-v1")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


assert sha((HERE / "dispatch.py").read_bytes()) == ACTOR
A = SimpleNamespace(**runpy.run_path(str(HERE / "dispatch.py"), init_globals={"EPOCH": EPOCH}))
OLD, NEW, RUNTIME = A.STATE, A.NEW, A.RUNTIME
REPLACED = A.PREVIOUS
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
LINK = SYSTEM / A.DISPATCH


def identify(h, inputs, registration, installation):
    """Bind one exact, still unused predecessor, preserving the original worker scope."""
    global PREDECESSOR, ORIGINAL, REGISTRATION, WATCHER, REPLACED_INSTALL, REPLACED_SCOPE, BACKUP
    assert all(re.fullmatch("[a-f0-9]{64}",d) and int(d,16) for d in (registration,installation))
    PREDECESSOR=inputs
    A.ORIGINAL_FILES,A.BEFORE=inputs["original"],inputs["replaced"]
    assert set(A.ORIGINAL_FILES)==A.ORIGINAL_NAMES and set(A.BEFORE)==A.PREVIOUS_NAMES
    assert set(inputs)=={"original","replaced","watcher","registration"}
    for value in (*A.ORIGINAL_FILES.values(),*A.BEFORE.values(),inputs["watcher"]["sha256"]):
        assert re.fullmatch("[a-f0-9]{64}",value) and int(value,16)
    assert A.ORIGINAL_FILES["verify-private.py"]==A.L["actor"]
    ORIGINAL=A.ref(OLD/SCOPE,A.ORIGINAL_FILES[SCOPE])
    REGISTRATION=A.ref(RUNTIME/"cadence-registration.json",registration)
    assert REGISTRATION==inputs["registration"]
    WATCHER=inputs["watcher"]
    assert WATCHER["path"]==str(RUNTIME/"terminal-watcher.json")
    label="verified-installation.json" if EPOCH=="231" else "installation.json"
    REPLACED_SCOPE=A.ref(REPLACED/SCOPE,A.BEFORE[SCOPE])
    REPLACED_INSTALL=A.ref(REPLACED/label,installation)
    assert installation==A.BEFORE[label]
    reg=h["bound"](REGISTRATION)
    watcher=h["bound"](WATCHER)
    assert watcher["registration"]==REGISTRATION and watcher["publication_authorized"] is False
    assert reg["unit"]==A.L["producer"] and reg["epoch"]==int(EPOCH)
    assert reg["profile"]==A.ref(RUNTIME/"profile.json",A.L["profile"])
    A.PRODUCER_IID=reg["invocation_id"]
    A.WATCHER_IID=watcher["watcher"]["InvocationID"]
    assert A.PRODUCER_IID!=A.WATCHER_IID
    for iid in (A.PRODUCER_IID,A.WATCHER_IID):
        assert re.fullmatch("[a-f0-9]{32}",iid) and int(iid,16)
    if EPOCH=="231":
        assert registration==A.L["registration"] and installation==A.PREVIOUS_231
        assert A.BEFORE["verify-private.py"]==A.PRIOR_ACTOR and ORIGINAL["sha256"]==A.L["worker_scope"]
        assert WATCHER["sha256"]==A.L["watch"]
        assert REPLACED_SCOPE["sha256"]=="959f701167cab1312bf728b1b029c36c56f173ea7a1a6e51d8c82c0d88c65de1"
        assert A.PRODUCER_IID==A.L["producer_invocation"] and A.WATCHER_IID==A.L["watcher_invocation"]
    else:
        assert inputs["original"]==inputs["replaced"] and REPLACED_SCOPE==ORIGINAL
        assert reg["terminal_slot"]==99001853 and reg["launched"] is True
    BACKUP=SYSTEM/("."+A.DISPATCH+".before-after227-"+A.BEFORE[A.DISPATCH])


def deployment(stage, scope, actor, service):
    assert sha(actor) == ACTOR and sha(service) == A.BEFORE[A.DISPATCH]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    body = encoded(scope)
    command = f"ExecStart=/usr/bin/python3 -IB {REPLACED / 'verify-private.py'} dispatch {A.BEFORE[SCOPE]}\n"
    assert service.endswith(command.encode()) and service.count(b"ExecStart=") == 1
    replacement = command.replace(str(REPLACED), str(NEW)).replace(A.BEFORE[SCOPE], sha(body))
    rows = {"verify-private.py": (actor, 0o400),
            SCOPE: (body, 0o400), A.DISPATCH: (service[:-len(command)] + replacement.encode(), 0o444)}
    members = [dict(source=str(stage / name), name=name, sha256=sha(raw), mode=mode)
               for name, (raw, mode) in sorted(rows.items())]
    plan = dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(NEW), members=members)
    return rows, plan


def verify_seal(rows, plan, seal):
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == plan["destination"] == str(NEW)
    assert seal["plan_sha256"] == sha(encoded(plan)) and seal["sealer_sha256"] == SEALER
    assert all(seal[k] is False for k in ("remote_mutations", "r2_mutations",
                                          "publication_authorized", "replay_launch_authorized"))
    members = {f["name"]: f for f in seal["members"]}
    assert len(members) == len(seal["members"]) and members.keys() == rows.keys()
    for source in plan["members"]:
        body, mode = rows[source["name"]]
        assert members[source["name"]] == dict(source, mode=f"{mode:04o}", bytes=len(body))


def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def directory(path, mode):
    info = path.lstat()
    assert stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == mode
    assert path.resolve(strict=True) == path and info.st_uid == info.st_gid == 0
    return info


def protected_references(h):
    """Recover the complete file set from already bound records, including both E231 generations."""
    protected={OLD/name:digest for name,digest in A.ORIGINAL_FILES.items()}
    protected.update({REPLACED/name:digest for name,digest in A.BEFORE.items()})
    def add(row):
        assert set(row)=={"path","sha256"}
        assert protected.setdefault(Path(row["path"]),row["sha256"])==row["sha256"]
    for item in (REGISTRATION,WATCHER,h["bound"](ORIGINAL)["roster_release"]):add(item)
    reg=h["bound"](REGISTRATION)
    for key in ("admission","profile","guard_plan","guard_release_fit","active_guard","launch_token"):
        add(reg[key])
    if EPOCH=="231":
        for key in ("node_plan","producer_control_release","startup_scope","startup_bootstrap_proof"):
            add(reg[key])
    else:
        add(reg["runner_plan"])
        add(h["bound"](reg["guard_release_fit"])["startup_release"])
        add(h["bound"](h["bound"](ORIGINAL)["roster_release"])["producer_release"])
    assert len(protected)==PROTECTED_COUNT
    return protected


def preserved(h, unused=True):
    for folder in {OLD,REPLACED}:directory(folder,0o555)
    assert A.capture(h,unused)==PREDECESSOR
    protected=protected_references(h)
    result={}
    for path,digest in protected.items():
        initial=list(stamp(path.lstat()))
        result[str(path)]=dict(sha256=A.checked(path,digest)["sha256"],identity=initial)
        assert list(stamp(path.lstat()))==initial
    return result


def healthy(reg, sample, now):
    assert sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
    assert sample["guard_sha256"] == GUARD and sample["producer_stop_enabled"] is True
    assert reg["guard_plan"] == A.ref(sample["plan"], sample["plan_sha256"])
    producer = sample["producer"]
    assert sample["producer_invocation_id"] == producer["invocation_id"] == reg["invocation_id"] == A.PRODUCER_IID
    assert producer["pid"] == reg["main_pid"] and producer["cgroup"] == "/system.slice/" + reg["unit"]
    assert (producer["load_state"], producer["active"], producer["sub"]) == ("loaded", "active", "running")
    assert producer["restarts"] == 0 and producer["result"] == "success"
    assert sample["trip_reason"] is sample["worker_observation_error"] is sample["root_physical_observation_error"] is None
    assert sample["root_physical_observation"]["exceeds_budget"] is False
    assert 0 <= now - sample["recorded_unix_seconds"] <= 18


def sample_at(reg, path, now):
    assert path.parent == RUNTIME / "guard-receipts" and path.resolve(strict=True) == path
    assert re.fullmatch(r"sample-[0-9a-f]{32}\.json", path.name)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        s = os.fstat(f.fileno())
        assert stat.S_ISREG(s.st_mode) and s.st_uid == s.st_gid == 0 and s.st_nlink == 1
        assert stat.S_IMODE(s.st_mode) in (0o600, 0o400) and 0 < s.st_size <= 65536
        data = f.read(65537)
        assert len(data) == s.st_size and stamp(s) == stamp(os.fstat(f.fileno())) == stamp(path.lstat())
    sample = json.loads(data)
    assert path.name == "sample-" + sample["guard_invocation_id"] + ".json"
    healthy(reg, sample, now)
    return dict(sample=A.ref(path, sha(data)), recorded=sample["recorded_unix_seconds"])


def verify_startup(reg, startup, plan):
    producer = startup["producer"]
    assert producer["unit"] == reg["unit"] == A.L["producer"] == plan["unit"]
    assert producer["producer_invocation_id"] == reg["invocation_id"] == A.PRODUCER_IID == plan["invocation_id"]
    assert producer["main_pid"] == reg["main_pid"] > 0
    assert producer["main_pid_start_ticks"] == reg["process_start_ticks"] > 0
    assert startup["guard_plan"] == reg["guard_plan"]
    assert plan["receipt_directory"] == str(RUNTIME/"guard-receipts")


def timer_231(reg, plan, token, sample):
    """Recover the exact timer identity from the original production bootstrap."""
    assert EPOCH == "231" and reg["launch_token"] == A.ref(
        RUNTIME/"tokens"/A.PRODUCER_IID/"guard-admission.json",
        "303108e6ad8f63e5f4f2bbc34c468ca1b223d6c3fed49b32e6e59601437509de")
    assert token["schema"] == "foundation-231-99958116-production-first-guard-token-v1"
    assert token["epoch"] == reg["epoch"] == 231 and token["publication_authorized"] is False
    assert token["unit"] == plan["unit"] == reg["unit"] == A.L["producer"]
    assert token["invocation_id"] == plan["invocation_id"] == reg["invocation_id"] == A.PRODUCER_IID
    assert token["admission"] == reg["admission"] and plan["receipt_directory"] == str(RUNTIME/"guard-receipts")
    assert token["guard_plan"] == token["guard_plan_readable"] == reg["guard_plan"]
    assert token["guard_sample_readable"] == A.ref(RUNTIME/"guard-proof-readable/sample.json", reg["active_guard"]["sha256"])
    assert reg["active_guard"]["path"] == str(RUNTIME/"guard-receipts"/("sample-"+sample["guard_invocation_id"]+".json"))
    healthy(reg, sample, sample["recorded_unix_seconds"])
    timer = token["guard_timer"]
    assert timer["ActiveState"] == "active"
    assert timer["Id"] == "horizon-231-99958116-retained-protective-dec12-v1.timer"
    assert timer["Unit"] == timer["Id"].removesuffix(".timer") + ".service"
    assert timer["InvocationID"] == token["guard_timer_invocation"] == "b016827dd0494653baa89c0df935943f"
    deadline = token["next_guard_monotonic_usec"]
    assert timer["typed_deadline_reply"] == "t " + str(deadline)
    assert timer["next_elapse_monotonic_usec"] == deadline > timer["observed_monotonic_usec"] > 0
    assert timer["typed_deadline_query"] == ["/usr/bin/busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/" + timer["Id"].replace("-", "_2d").replace(".", "_2e"),
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic"]
    assert token["completed_guard"] == dict(Id=timer["Unit"], InvocationID=sample["guard_invocation_id"],
        ActiveState="inactive", ExecMainStatus="0", MainPID="0", Result="success")
    return dict(Id=timer["Id"], InvocationID=timer["InvocationID"], Triggers=timer["Unit"], ActiveState="active")


def timer_229(reg, plan, startup, accepted, token):
    assert EPOCH=="229"
    verify_startup(reg,startup,plan)
    assert reg["launch_token"]["path"]==str(RUNTIME/"tokens"/A.PRODUCER_IID/"guard-admission.json")
    assert accepted["startup_release"]["path"]==str(RUNTIME/"startup-release.json")
    assert accepted["schema"]=="foundation-epoch229-99001853-disk-guard-release-fit-v1"
    assert accepted["publication_authorized"] is False
    assert token["guard_plan"]==accepted["guard_plan"]==reg["guard_plan"]
    assert token["unit"]==reg["unit"] and token["admission"]==reg["admission"]
    assert token["invocation_id"]==accepted["invocation_id"]==reg["invocation_id"]
    assert startup["guard_deadline"]==token["guard_deadline"]
    deadline=token["guard_deadline"]
    assert deadline["next_elapse_monotonic_usec"]>deadline["observed_monotonic_usec"]>0
    timer=startup["timer"]
    assert timer["InvocationID"]==token["guard_timer_invocation"]==token["guard_deadline"]["timer_invocation"]
    assert re.fullmatch("[0-9a-f]{32}",timer["InvocationID"]) and int(timer["InvocationID"],16)
    assert timer["Id"]=="horizon-229-99001853-retained-disk-protective-v1.timer"
    assert timer["Triggers"]==timer["Id"].removesuffix(".timer")+".service"
    assert timer["ActiveState"]=="active"
    return timer


def watcher_properties(record):
    assert record["ActiveState"] == "active" and record["InvocationID"] == A.WATCHER_IID
    assert int(record["MainPID"]) > 1
    expected = dict(AllowedCPUs=A.ADMIN, OnSuccess=A.DISPATCH, MemoryMax=str(2<<30),
                    MemorySwapMax="0", MainPID=record["MainPID"], InvocationID=A.WATCHER_IID, ActiveState="active")
    if EPOCH == "231":
        assert record == {k:expected[k] for k in ("MainPID", "InvocationID", "ActiveState")}
    else:
        assert record == {k:v for k,v in expected.items() if k!="OnSuccess"}
    return expected


def active(v, h):
    """Check both unchanged owners and the newest guard on each side of the exchange."""
    assert not os.path.lexists(RUNTIME / "terminal.json")
    assert A.capture(h) == PREDECESSOR
    reg = h["bound"](REGISTRATION)
    watcher = h["bound"](WATCHER)
    assert (watcher["unit"], reg["unit"]) == (v["WATCHER"], v["PRODUCER"])
    assert reg["guard_plan"] == h["reference"](RUNTIME / "guard-plan.json")
    plan = h["bound"](reg["guard_plan"])
    if EPOCH == "231":
        timer = timer_231(reg, plan, h["bound"](reg["launch_token"]), h["bound"](reg["active_guard"]))
    else:
        accepted=h["bound"](reg["guard_release_fit"])
        timer=timer_229(reg,plan,h["bound"](accepted["startup_release"]),accepted,h["bound"](reg["launch_token"]))
    assert timer["Id"] == v["GUARD"] + ".timer" and timer["Triggers"] == v["GUARD"] + ".service"
    assert h["props"](timer["Id"], "Id,ActiveState,InvocationID,Triggers,Job,Result") == dict(timer, Job="", Result="success")
    ticks = {}
    for name, pid, iid, exe in ((reg["unit"], reg["main_pid"], A.PRODUCER_IID, reg["node_path"]),
                                (watcher["unit"], int(watcher["watcher"]["MainPID"]), A.WATCHER_IID,
                                 watcher["artifact"]["path"])):
        group = "/system.slice/" + name
        expected = dict(LoadState="loaded", ActiveState="active", SubState="running", InvocationID=iid,
                        MainPID=str(pid), ControlGroup=group, Job="", NRestarts="0", Result="success")
        if name == watcher["unit"]:
            expected.update(watcher_properties(watcher["watcher"]))
        assert h["props"](name, ",".join(expected)) == expected
        proc = Path("/proc") / str(pid)
        def start():
            return int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])
        before = start()
        assert before > 0 and (proc / "cgroup").read_text().strip() == "0::" + group
        assert (proc / "exe").resolve(strict=True) == Path(exe)
        assert before == start()
        ticks[name] = before
    assert ticks[reg["unit"]] == reg["process_start_ticks"]
    latest = max((RUNTIME / "guard-receipts").glob("sample-*.json"), key=lambda p: p.stat().st_mtime_ns)
    healthy_guard = sample_at(reg, latest, time.time())
    assert not os.path.lexists(RUNTIME / "terminal.json")
    return dict(process_start_ticks=ticks, timer=timer, guard=healthy_guard)


def no_attempt(h):
    for unit in (A.DISPATCH, A.COLLECTION, A.UNIT):
        h["drained"](unit)
        assert h["props"](unit, "InvocationID") == dict(InvocationID="")
        for match in (["_SYSTEMD_UNIT=" + unit],
                      ["_PID=1", "UNIT=" + unit, "MESSAGE_ID=39f53479d3a045ac8e11786248231fbf"],
                      ["_PID=1", "UNIT=" + unit, "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"]):
            assert not subprocess.check_output(["journalctl", "-b", "-n", "1", "--no-pager", "-o", "json",
                                                *match], timeout=15).strip(), unit


def validate_handler(props, unit, folder, scope):
    assert (unit == A.COLLECTION and folder == OLD) or (unit == A.DISPATCH and folder in (REPLACED, NEW))
    assert props["User"] in ("", "0", "root") and props["RuntimeMaxUSec"] in ("3min", "180s", "180000000")
    required = dict(LoadState="loaded", DropInPaths="", Type="exec", TasksMax="64", KillMode="control-group",
                    Restart="no", NoNewPrivileges="yes", PrivateNetwork="yes", AllowedCPUs=A.ADMIN, MemorySwapMax="0",
                    MemoryMax=str(1 << 30), UMask="0077", ActiveState="inactive", MainPID="0", ControlPID="0",
                    ControlGroup="", Job="", InvocationID="")
    assert all(props[k] == value for k, value in required.items())
    assert props["FragmentPath"] in (str(SYSTEM / unit), str(folder / unit))
    if unit == A.DISPATCH:
        assert re.fullmatch("[0-9a-f]{64}", scope)
    cmd = "collect" if unit == A.COLLECTION else "dispatch " + scope
    marker = f"argv[]=/usr/bin/python3 -IB {folder / 'verify-private.py'} {cmd} ;"
    assert props["ExecStart"].count("argv[]=") == 1 and props["ExecStart"].startswith("{ path=/usr/bin/python3 ; " + marker)


def managers(v, h, destination):
    result = {}
    fields = ("LoadState,FragmentPath,ActiveState,Job,MainPID,ControlPID,ControlGroup,ExecStart,InvocationID,"
              "Type,User,TasksMax,KillMode,Restart,PrivateNetwork,NoNewPrivileges,"
              "AllowedCPUs,MemoryMax,MemorySwapMax,RuntimeMaxUSec,UMask,DropInPaths")
    for unit, folder in ((A.DISPATCH, destination), (A.COLLECTION, OLD)):
        props = h["props"](unit, fields)
        digest = h["reference"](folder / unit)["sha256"]
        A.checked_unit_link(unit, folder, props["FragmentPath"], digest)
        validate_handler(props, unit, folder, h["reference"](folder / SCOPE)["sha256"])
        result[unit] = props
    return result


def link_id(path, target):
    before = path.lstat()
    assert stat.S_ISLNK(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o777
    assert before.st_uid == before.st_gid == 0 and before.st_nlink == 1
    assert os.readlink(path) == str(target) and path.resolve(strict=True) == target
    assert stamp(path.lstat()) == stamp(before)
    return dict(target=str(target), device=before.st_dev, inode=before.st_ino)


def render_scope(reference,plan,old):
    controls=plan["accepted_controls"]
    return dict(schema=f"foundation-epoch{EPOCH}-after227-dispatch-scope-v1", predecessor=PREDECESSOR,
        plan=reference, replaced_installation=REPLACED_INSTALL, replaced_scope=REPLACED_SCOPE,
        admin_cpu=int(A.ADMIN), runtime_seconds=A.L["seconds"], actor=A.ref(NEW/"verify-private.py",ACTOR),
        actor_source=A.SOURCE,worker_scope=ORIGINAL,registration=REGISTRATION,watcher=WATCHER,
        prior_installation=A.ref(OLD/"installation.json",A.ORIGINAL_FILES["installation.json"]),
        handback_unit=A.DISPATCH,collection_unit=A.COLLECTION,verifier_unit=A.UNIT,verifier_cpus=A.CPUS,
        reader=old["reader"],collector=controls["collector"],native=controls["native"],fleet=controls["fleet"],
        verification_roster=controls["native"],roster_release=plan["native_release"],private=BUILD,published=RESTORED,
        admission_issued=False,publication_authorized=False,producer=A.L["producer"],
        guarded_replay_profile=old["guarded_replay_profile"])


def proof_fields(plan):
    assert plan["source_revision"]==BUILD and plan["restored"]==RESTORED
    assert plan["schema"]=="foundation-epoch227-checkpoint-98265248-first-launch-plan-v1"
    assert plan["source_overlay"]["paths"] and len(plan["source_overlay"]["paths"])==17
    assert set(plan["accepted_controls"])==set(plan["control_drains"])=={"native","collector","fleet"}
    assert plan["publication_authorized"] is plan["replay_admitted"] is False
    return dict(builds=plan["accepted_controls"],release=plan["native_release"],drains=plan["control_drains"])


def prepare_data(args,v,h):
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    own=A.SOURCE.removesuffix("dispatch.py")+"transition.py"
    assert v["git"]("show",tip+":"+own)==Path(__file__).read_bytes()
    actor=(HERE/"dispatch.py").read_bytes()
    assert v["git"]("show",tip+":"+A.SOURCE)==actor
    identify(h,A.capture(h),args.registration_sha,args.prior_installation_sha)
    old,release=A.check_original(v,h,PREDECESSOR)
    baseline=preserved(h)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["boot_id"]==boot
    reference=A.ref(A.TOOLS/"launch-plan.json",args.plan_sha)
    launch_plan=A.plan_review(h,reference)
    controls=proof_fields(launch_plan)
    for kind in ("native","fleet"):
        assert h["bound"](controls["builds"][kind])["source_hashes"][A.SOURCE]==ACTOR
    scope=render_scope(reference,launch_plan,old)
    roster,original=A.qualify(v,h,scope)
    assert original==old and roster==launch_plan["roster"]
    reader=v["plan"]()
    assert reader["reader"]==old["reader"] and reader["tip"]==tip and reader["compiled_paths"]==77
    assert len(reader["scope_paths"])==28
    assert h["bound"](WATCHER)["artifact"]==(release[A.L["old_role"]]["collector"] if EPOCH=="231" else release["collector"])
    assert len(h["bound"](release["native_builds"]["collector"])["source_hashes"])==(151 if EPOCH=="231" else 154)
    assert v["git"]("rev-parse","origin/account-updates").decode().strip()==tip and preserved(h)==baseline
    rows,plan=deployment(args.stage,scope,actor,(REPLACED/A.DISPATCH).read_bytes())
    proof=dict(schema=f"foundation-epoch{EPOCH}-after227-dispatch-prepared-v1",boot_id=boot,
        replaced_installation=REPLACED_INSTALL,replaced_scope=REPLACED_SCOPE,stage=str(args.stage),checked_tip=tip,
        private=BUILD,published=RESTORED,source_operator=sha(Path(__file__).read_bytes()),
        collector=release["native_builds"]["collector"],protected=baseline,controls=controls,
        original_links=original_links(args,h),worker_scope=ORIGINAL,prior_installation=h["reference"](OLD/"installation.json"),
        scope=A.ref(NEW/SCOPE,sha(rows[SCOPE][0])),service_sha256=sha(rows[A.DISPATCH][0]),
        reader=reader["reader"],launch_plan=reference,plan=A.ref(args.stage/"deployment-plan.json",sha(encoded(plan))),
        registration=REGISTRATION,watcher=WATCHER,publication_authorized=False,admission_issued=False)
    return rows,plan,proof


def sync(folder):
    fd = os.open(folder, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def persist(h, stage, rows, plan, proof):
    assert not os.path.lexists(stage) and not os.path.lexists(NEW)
    stage.mkdir(mode=0o700)
    directory(stage, 0o700)
    for name, (body, _) in rows.items():
        with (stage / name).open("xb") as out:
            os.fchmod(out.fileno(), 0o400)
            out.write(body)
            out.flush()
            os.fsync(out.fileno())
    assert h["publish"](stage / "deployment-plan.json", plan) == proof["plan"]
    prepared = h["publish"](stage / "prepared.json", proof)
    return dict(prepared=prepared, scope=proof["scope"], plan=proof["plan"],
                seal_command=[str(A.V / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"),
                              proof["plan"]["path"], "--plan-sha256", proof["plan"]["sha256"],
                              "--self-sha256", SEALER], publication_authorized=False, unit_started_by_operator=False)


def compare_prepared(v, previous, checked):
    """A published descendant is usable only after recomputing every other field."""
    tip = previous["checked_tip"]
    assert re.fullmatch("[0-9a-f]{40}", tip)
    assert previous == dict(checked, checked_tip=tip)
    v["git"]("merge-base", "--is-ancestor", checked["published"], tip)
    v["git"]("merge-base", "--is-ancestor", tip, checked["checked_tip"])


def checked_package(v, h, rows, plan, proof, prepared):
    directory(NEW, 0o555)
    stage = Path(proof["stage"])
    directory(stage, 0o700)
    compare_prepared(v, h["bound"](prepared), proof)
    assert h["bound"](proof["plan"]) == plan
    assert {p.name for p in stage.iterdir()} == rows.keys() | {"deployment-plan.json", "prepared.json"}
    names = {p.name for p in NEW.iterdir()}
    expected = rows.keys() | {CATALOG, "SHA256SUMS"}
    assert names == expected or names == expected | {"installation.json"}
    seal = h["reference"](NEW / CATALOG)
    verify_seal(rows, plan, h["bound"](seal))
    lines = {CATALOG: seal["sha256"]}
    for name, (data, mode) in rows.items():
        digest = sha(data)
        A.checked(stage / name, digest)
        A.checked(NEW / name, digest)
        assert stat.S_IMODE((NEW / name).lstat().st_mode) == mode
        lines[name] = digest
    checksum = "".join(lines[name] + "  " + name + "\n" for name in sorted(lines))
    A.checked(NEW / "SHA256SUMS", sha(checksum.encode()))
    return seal


def switch_layout(intent, active_link, backup):
    old = intent["previous_link"]
    new = intent["replacement_link"]
    assert old["target"] == str(REPLACED / A.DISPATCH) and new["target"] == str(NEW / A.DISPATCH)
    assert old["device"] == new["device"] and old["inode"] != new["inode"]
    if active_link == old and backup == new:
        return "pending"
    assert active_link == new and backup == old
    return "exchanged"


def layout(intent):
    current = os.readlink(LINK)
    assert current in (str(NEW / A.DISPATCH), str(REPLACED / A.DISPATCH))
    backup = REPLACED if current == str(NEW / A.DISPATCH) else NEW
    return switch_layout(intent, link_id(LINK, Path(current)), link_id(BACKUP, backup / A.DISPATCH))


def exchange(intent):
    assert layout(intent) == "pending"
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    fd = os.open(SYSTEM, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        # RENAME_EXCHANGE preserves both original directory entries without an absent-link interval.
        if rename(fd, os.fsencode(LINK.name), fd, os.fsencode(BACKUP.name), 2):
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code))
        os.fsync(fd)
    finally:
        os.close(fd)
    assert layout(intent) == "exchanged"


def installation_record(proof, prepared, seal, previous, replacement, collection):
    return dict(schema=f"foundation-epoch{EPOCH}-after227-dispatch-installation-v1",
                scope=proof["scope"], actor=A.ref(NEW / "verify-private.py", ACTOR),
                replaced_installation=REPLACED_INSTALL, replaced_scope=REPLACED_SCOPE,
                worker_scope=ORIGINAL, prior_installation=proof["prior_installation"],
                registration=REGISTRATION, watcher=WATCHER, prepared=prepared, seal=seal,
                previous_link=previous, replacement_link=replacement, retained_link=str(BACKUP),
                collection_link=collection, units={A.DISPATCH: A.ref(NEW / A.DISPATCH, proof["service_sha256"]),
                                                  A.COLLECTION: A.ref(OLD / A.COLLECTION, A.ORIGINAL_FILES[A.COLLECTION])},
                publication_authorized=False, unit_started_by_operator=False, admission_issued=False,
                requires_confirmation=str(NEW / "verified-installation.json"))


def predecessor_links(h,dispatch,collection):
    """Retain the original worker and the E231 pre-E229 dispatcher link."""
    assert dispatch["target"]==str(REPLACED/A.DISPATCH)
    assert collection["target"]==str(OLD/A.COLLECTION)
    if EPOCH=="229":
        assert REPLACED==OLD and REPLACED_SCOPE==ORIGINAL
        drop=SYSTEM/("epoch229-99001853-retained-disk-terminal-v1.service.d")/"229-independent-poh.conf"
        link_id(drop,OLD/"terminal-onsuccess.conf")
        assert h["bound"](REPLACED_INSTALL)["watcher_onsuccess"]==h["reference"](OLD/"terminal-onsuccess.conf")
    else:
        previous=h["bound"](h["bound"](REPLACED_INSTALL)["installation"])
        assert previous["replacement_link"]==dispatch and previous["collection_link"]==collection
        assert previous["replaced_scope"]==ORIGINAL
        initial=SYSTEM/("."+A.DISPATCH+".before-after229-"+A.ORIGINAL_FILES[A.DISPATCH])
        assert previous["retained_link"]==str(initial) and initial!=BACKUP
        assert link_id(initial,OLD/A.DISPATCH)==previous["previous_link"]
    return dict(dispatch=dispatch,collection=collection)


def unused_original(v, h):
    """Bind the untouched direct links and their owners before preparation."""
    no_attempt(h)
    managers(v, h, REPLACED)
    assert not os.path.lexists(BACKUP)
    active(v, h)
    return predecessor_links(h, dispatch=link_id(LINK, REPLACED / A.DISPATCH),
                collection=link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION))


def original_links(args, h):
    """Installation can resume after an exchange only with the original intent."""
    if args.action == "prepare":
        return predecessor_links(h, dispatch=link_id(LINK, REPLACED / A.DISPATCH),
                    collection=link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION))
    prepared = h["bound"](A.ref(args.stage / "prepared.json", args.prepared_sha))
    links = prepared["original_links"]
    dispatch = LINK if os.readlink(LINK) == str(REPLACED / A.DISPATCH) else BACKUP
    assert link_id(dispatch, REPLACED / A.DISPATCH) == links["dispatch"]
    assert link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION) == links["collection"]
    return predecessor_links(h, **links)


def install(v, h, args, rows, plan, proof):
    prepared = A.ref(args.stage / "prepared.json", args.prepared_sha)
    seal = checked_package(v, h, rows, plan, proof, prepared)
    with h["cycle_lock"]():
        assert SYSTEM.resolve(strict=True) == SYSTEM and SYSTEM.lstat().st_uid == SYSTEM.lstat().st_gid == 0
        assert not SYSTEM.lstat().st_mode & 0o022
        assert checked_package(v, h, rows, plan, proof, prepared) == seal
        assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == proof["checked_tip"]
        assert preserved(h) == proof["protected"]
        no_attempt(h)
        before = active(v, h)
        links = predecessor_links(h, **proof["original_links"])
        collection = link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION)
        assert collection == links["collection"]
        path = NEW / "installation.json"
        if os.path.lexists(path):
            receipt = h["reference"](path)
            saved = h["bound"](receipt)
            intent = installation_record(proof, prepared, seal, saved["previous_link"], saved["replacement_link"], collection)
            assert saved == intent
        else:
            assert proof["replaced_installation"]==REPLACED_INSTALL and proof["replaced_scope"]==REPLACED_SCOPE
            assert A.capture(h) == PREDECESSOR
            saved = h["bound"](proof["prior_installation"])
            if EPOCH=="231":
                assert saved["scope"]==ORIGINAL and saved["actor"]==A.ref(OLD/"verify-private.py",A.L["actor"])
            else:
                assert h["bound"](saved["prepared"])["scope"]==ORIGINAL and saved["watcher"]==WATCHER
            assert saved["units"] == {k:A.ref(OLD / k, A.ORIGINAL_FILES[k]) for k in (A.DISPATCH, A.COLLECTION)}
            managers(v, h, REPLACED)
            previous = link_id(LINK, REPLACED / A.DISPATCH)
            assert previous == links["dispatch"]
            if not os.path.lexists(BACKUP):
                os.symlink(NEW / A.DISPATCH, BACKUP)
                sync(SYSTEM)
            # A crash between exclusive symlink creation and the intent record
            # leaves just the expected, unused root link. Any other target fails.
            replacement = link_id(BACKUP, NEW / A.DISPATCH)
            intent = installation_record(proof, prepared, seal, previous, replacement, collection)
            # Stage this binding first so that an immediate watcher trigger always has its input.
            receipt = h["publish"](path, intent)
        assert intent["previous_link"] == links["dispatch"]
        if layout(intent) == "pending":
            managers(v, h, REPLACED)
            no_attempt(h)
            assert active(v, h)["process_start_ticks"] == before["process_start_ticks"]
            assert link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION) == collection
            exchange(intent)
        assert layout(intent) == "exchanged"
        h["run"]("systemctl", "daemon-reload")
        effective = managers(v, h, NEW)
        assert A.installed(v, h, proof["scope"]) == intent
        assert link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION) == collection and link_id(BACKUP, REPLACED / A.DISPATCH) == links["dispatch"]
        assert layout(intent) == "exchanged"
        assert predecessor_links(h, **links) == links
        no_attempt(h)
        assert preserved(h) == proof["protected"] and checked_package(v, h, rows, plan, proof, prepared) == seal
        assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == proof["checked_tip"]
        after = active(v, h)
        assert before["process_start_ticks"] == after["process_start_ticks"] and before["timer"] == after["timer"]
        complete = dict(schema=f"foundation-epoch{EPOCH}-after227-dispatch-verified-installation-v1",
                        replaced_installation=REPLACED_INSTALL,replaced_scope=REPLACED_SCOPE,
                        installation=receipt, registration=REGISTRATION, scope=proof["scope"], prepared=prepared,
                        seal=seal, prior_installation=proof["prior_installation"], managers=effective,
                        before=before, after=after, worker_scope=ORIGINAL, watcher=WATCHER,
                        switched=True, original_link_retained=True, original_files_unchanged=True,
                        installed_tip=proof["checked_tip"],
                        unit_started_by_operator=False, publication_authorized=False, admission_issued=False)
        return h["publish"](NEW / "verified-installation.json", complete)


def evidence(h,digest):
    """Check bounded control receipts without executing actors, querying PID 1 or opening artifacts."""
    assert re.fullmatch("[0-9a-f]{64}",digest)
    root=A.ref(NEW/"verified-installation.json",digest)
    read=h["bound"]
    doc=read(root)
    assert doc["schema"]==f"foundation-epoch{EPOCH}-after227-dispatch-verified-installation-v1"
    assert doc["switched"] is doc["original_link_retained"] is doc["original_files_unchanged"] is True
    assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
    assert doc["scope"]["path"]==str(NEW/SCOPE)
    scope=read(doc["scope"])
    inputs=scope["predecessor"]
    identify(h,inputs,doc["registration"]["sha256"],doc["replaced_installation"]["sha256"])
    prepared=read(doc["prepared"])
    stage=Path(prepared["stage"])
    assert stage.parent==STAGES and re.fullmatch("install-"+EPOCH+"-v[1-9][0-9]*",stage.name)
    assert doc["prepared"]["path"]==str(stage/"prepared.json")
    assert prepared["plan"]["path"]==str(stage/"deployment-plan.json")
    assert prepared["schema"]==f"foundation-epoch{EPOCH}-after227-dispatch-prepared-v1"
    assert prepared["source_operator"]==sha(Path(__file__).read_bytes())
    assert prepared["private"]==BUILD and prepared["published"]==RESTORED
    assert prepared["publication_authorized"] is prepared["admission_issued"] is False
    assert doc["installation"]["path"]==str(NEW/"installation.json")
    assert doc["seal"]["path"]==str(NEW/CATALOG)
    original=A.ref(OLD/"installation.json",A.ORIGINAL_FILES["installation.json"])
    refs=dict(verified_installation=root,installation=doc["installation"],scope=doc["scope"],
        prior_installation=original,worker_scope=ORIGINAL,replaced_scope=REPLACED_SCOPE,
        replaced_installation=REPLACED_INSTALL,registration=REGISTRATION,watcher=WATCHER,
        prepared=doc["prepared"],seal=doc["seal"])
    for name,item in refs.items():
        if name!="verified_installation":assert doc[name]==item
        if name not in ("verified_installation","installation","prepared","seal"):assert prepared[name]==item
    assert doc["before"]["process_start_ticks"]==doc["after"]["process_start_ticks"]
    assert doc["before"]["timer"]==doc["after"]["timer"]
    assert re.fullmatch("[a-f0-9]{40}",doc["installed_tip"])
    reg=read(REGISTRATION)
    ticks=doc["before"]["process_start_ticks"]
    watcher=read(WATCHER)
    watcher_properties(watcher["watcher"])
    assert set(ticks)=={reg["unit"],watcher["unit"]} and ticks[watcher["unit"]]>0
    assert ticks[reg["unit"]]==reg["process_start_ticks"]>0
    guard_plan=read(reg["guard_plan"])
    token=read(reg["launch_token"])
    if EPOCH=="231":
        timer=timer_231(reg,guard_plan,token,read(reg["active_guard"]))
    else:
        accepted=read(reg["guard_release_fit"])
        timer=timer_229(reg,guard_plan,read(accepted["startup_release"]),accepted,token)
    assert doc["before"]["timer"]==timer
    for measurement in (doc["before"],doc["after"]):
        sample=measurement["guard"]["sample"]
        path=Path(sample["path"])
        assert path.parent==RUNTIME/"guard-receipts" and re.fullmatch(r"sample-[0-9a-f]{32}\.json",path.name)
        assert re.fullmatch("[0-9a-f]{64}",sample["sha256"])
        assert measurement["guard"]["recorded"]>0
    old=read(ORIGINAL)
    assert old["actor"]==A.ref(OLD/"verify-private.py",A.L["actor"])
    assert old["guarded_replay_profile"]==reg["profile"] and old["handback_unit"]==A.DISPATCH
    assert old["collection_unit"]==A.COLLECTION and old["verifier_cpus"]==A.CPUS
    assert prepared["reader"]==old["reader"]
    release=read(old["roster_release"])
    assert prepared["boot_id"]==release["boot_id"]
    assert prepared["collector"]==release["native_builds"]["collector"]
    assert watcher["artifact"]==(release[A.L["old_role"]]["collector"] if EPOCH=="231" else release["collector"])
    installation=read(refs["installation"])
    links=prepared["original_links"]
    assert installation==installation_record(prepared,refs["prepared"],refs["seal"],
        links["dispatch"],installation["replacement_link"],links["collection"])
    assert switch_layout(installation,installation["replacement_link"],installation["previous_link"])=="exchanged"
    assert links["collection"]["target"]==str(OLD/A.COLLECTION)
    assert links["collection"]["device"]==links["dispatch"]["device"]
    assert len({links["collection"]["inode"],links["dispatch"]["inode"],installation["replacement_link"]["inode"]})==3
    if EPOCH=="231":
        earlier=read(REPLACED_INSTALL)
        assert earlier["scope"]==REPLACED_SCOPE and earlier["worker_scope"]==ORIGINAL
        assert earlier["registration"]==REGISTRATION and earlier["watcher"]==WATCHER
        assert earlier["prior_installation"]==original and earlier["switched"] is True
        intent=read(earlier["installation"])
        assert intent["replacement_link"]==links["dispatch"] and intent["collection_link"]==links["collection"]
    else:
        assert read(read(original)["prepared"])["scope"]==ORIGINAL
        assert read(original)["watcher"]==WATCHER
    for unit,folder in ((A.DISPATCH,NEW),(A.COLLECTION,OLD)):
        validate_handler(doc["managers"][unit],unit,folder,doc["scope"]["sha256"])
    plan=read(prepared["launch_plan"])
    assert prepared["launch_plan"]["path"]==str(A.TOOLS/"launch-plan.json")
    assert prepared["controls"]==proof_fields(plan)
    assert scope==render_scope(prepared["launch_plan"],plan,old)
    rows=prepared["protected"]
    assert len(rows)==PROTECTED_COUNT
    for path,value in protected_references(h).items():
        row=rows[str(path)]
        stamp_row=row["identity"]
        assert row["sha256"]==value and len(stamp_row)==9
        assert stamp_row[3]==0 and stamp_row[5]==1
        assert stat.S_ISREG(stamp_row[2]) and not stamp_row[2]&0o222
    seal=read(doc["seal"]);deployment_plan=read(prepared["plan"])
    assert seal["schema"]=="jetstreamer-sealed-deployment-receipt-v1"
    assert deployment_plan["schema"]=="jetstreamer-sealed-deployment-plan-v1"
    assert seal["plan_sha256"]==prepared["plan"]["sha256"] and seal["sealer_sha256"]==SEALER
    assert seal["destination"]==deployment_plan["destination"]==str(NEW)
    assert all(seal[k] is False for k in ("remote_mutations","r2_mutations","publication_authorized","replay_launch_authorized"))
    expected={"verify-private.py":(ACTOR,0o400),SCOPE:(doc["scope"]["sha256"],0o400),
              A.DISPATCH:(prepared["service_sha256"],0o444)}
    assert len(seal["members"])==len(deployment_plan["members"])==len(expected)
    assert {m["name"] for m in seal["members"]}==set(expected)
    for name,(digest,mode) in expected.items():
        source=dict(source=str(stage/name),name=name,sha256=digest,mode=mode)
        assert source in deployment_plan["members"]
        [member]=[m for m in seal["members"] if m["name"]==name]
        assert member["bytes"]>0 and member==dict(source,mode=f"{mode:04o}",bytes=member["bytes"])
    refs.update(plan["accepted_controls"],roster_release=plan["native_release"],launch_plan=prepared["launch_plan"])
    return dict(schema=f"foundation-epoch{EPOCH}-after227-dispatch-report-v1",prior_custody_mapping={},
        additive_references=refs,installed_only=True,publication_authorized=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cli=parser.add_subparsers(dest="action",required=True)
    for op in ("prepare","install"):
        command=cli.add_parser(op)
        command.add_argument("--stage",type=Path,required=True)
        command.add_argument("--registration-sha",required=True)
        command.add_argument("--prior-installation-sha",required=True)
        command.add_argument("--plan-sha",required=True)
        if op=="install":command.add_argument("--prepared-sha",required=True)
    cli.add_parser("evidence").add_argument("--installation-sha",required=True)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    os.umask(0o077)
    if args.action=="evidence":
        assert sha((HERE/"launch.py").read_bytes())==LAUNCH_SHA
        return evidence(runpy.run_path(str(HERE/"launch.py")),args.installation_sha)
    for digest in (args.registration_sha,args.prior_installation_sha,args.plan_sha):
        assert re.fullmatch("[0-9a-f]{64}",digest)
    assert args.stage.parent==STAGES and args.stage.resolve()==args.stage
    assert re.fullmatch("install-"+EPOCH+"-v[1-9][0-9]*",args.stage.name)
    assert STAGES.resolve(strict=True)==STAGES and not STAGES.stat().st_mode&0o022
    assert STAGES.stat().st_uid==0
    if args.action=="install":
        assert re.fullmatch("[0-9a-f]{64}",args.prepared_sha)
    else:
        assert not os.path.lexists(NEW) and not os.path.lexists(args.stage)
    v=A.original();h=v["helper"]()
    rows,plan,proof=prepare_data(args,v,h)
    if args.action=="prepare":
        assert unused_original(v,h)==proof["original_links"]
        assert preserved(h)==proof["protected"]
        return persist(h,args.stage,rows,plan,proof)
    return install(v,h,args,rows,plan,proof)


if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True))
