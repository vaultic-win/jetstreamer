"""Prepare and install one dispatch-only E212 or E266 transition for E256 delivery."""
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
import time
from types import SimpleNamespace

if not __debug__:
    raise SystemExit("Assertions must be enabled")

HERE = Path(__file__).resolve().parent
assert EPOCH in (212,266)
ACTOR_NAME = f"dispatch{EPOCH}.py"
WRAPPER = f"transition{EPOCH}.py"
if EPOCH==212:
    SLOT, ADMIN, VERIFIER = 91692166, "25", [20,21]
    LABEL,COLLECTOR_INPUTS = "retained212_91692166_v2",169
    ACTOR = "8cd4f8a1a3905574644b5f98251e004a276588e02ec1087e3f651353f6dcfbe4"
    STARTUP = "d0c4638faed09e598a7ed66a30b2097cf87009b6b706cd04eaa3b0a09901c4d7"
    RUNNER = "afb4a727c576f904265f1232a9df6edc522ed57c87d5633a13b5dae3183d1bce"
    IDENTITY = (66305,106157859,stat.S_IFREG|0o440,0,1000,1,1982,1797158298274853745,1797158298274853745)
    WORKER_COLLECTOR = "horizon212-91692166-joint-controls-dec13-v2-collector"
else:
    SLOT, ADMIN, VERIFIER = 115174703, "63", [56,57]
    LABEL,COLLECTOR_INPUTS = "retained266_115174703",173
    ACTOR = "7be2d1e02a0718503fcb938f5d52573e03fea953ac4b9f1ada7a492900f98b8e"
    STARTUP = "957e5e8a72045a06c6a3308174f7783abb332ce77539901ab7ab142bf28b5efd"
    RUNNER = "8284526d1abfe344ba92ca21bcfca7db41ff4c45f10a86034df36a9a3d93afa0"
    IDENTITY = (66305,107427055,stat.S_IFREG|0o440,0,1000,1,1988,1797163710279093689,1797163710279093689)
    WORKER_COLLECTOR = "horizon266-115174703-joint-controls-dec13-v2-collector"
SCHEMA = f"foundation-epoch{EPOCH}-{SLOT}-after256-dispatch"
BUILDS = ("native","collector","fleet")
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
PREFIX = "scripts/horizon_foundation_delivery247_20261124/"
PACKAGE=PREFIX+"epoch256_delivery_recovery_v1/"
GATE=runpy.run_path(str(HERE/'source_gate.py'))
SYSTEM = Path("/run/systemd/system")
PRIVATE = Path("/home/ubuntu/.jetstreamer-private")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


DONOR=HERE.with_name("epoch266_115174703_peer_dispatch_v1")
assert sha((DONOR/"transition212.py").read_bytes())=="716f25efb05ed7906d46179109bb6aea056edd75de37a13117f528f7c01f50e7"
assert sha((DONOR/"source_gate.py").read_bytes())=="8c951da7631e1a5cc3f5ee06af63ddf4c68df8eb62a6cffe5ca037d73a94ea35"
OLD_GATE=runpy.run_path(str(DONOR/"transition212.py"))
assert sha((HERE / ACTOR_NAME).read_bytes()) == ACTOR
A = SimpleNamespace(**runpy.run_path(str(HERE / ACTOR_NAME)))
OLD, NEW, RUNTIME = A.STATE, A.NEW, A.RUNTIME
LINK = SYSTEM / A.DISPATCH
PREVIOUS = A.PREVIOUS
PREVIOUS_REF=A.ref(PREVIOUS/A.PRIOR_RECEIPT,A.PRIOR[A.PRIOR_RECEIPT])
BACKUP = SYSTEM / ("." + A.DISPATCH + ".before-after256-" + PREVIOUS_REF['sha256'])
PROJECTORS={'account_controller.py':A.PROJECTOR_SHA,'account_controller_v1.py':A.ORIGINAL_PROJECTOR_SHA}
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
ORIGINAL = A.ref(OLD / SCOPE, A.V1[SCOPE])
REGISTRATION = A.ref(RUNTIME / "cadence-registration.json", A.REGISTRATION)
WATCHER = A.ref(RUNTIME / "terminal-watcher.json", A.WATCH)


def verify_sources(v,args):
    tip=v["git"]("rev-parse","origin/account-updates").decode().strip()
    assert args.revision==GATE['PRIVATE'] and args.published==GATE['RESTORED']
    for left,right in ((args.revision,args.published),(args.published,tip)):
        v['git']('merge-base','--is-ancestor',left,right)
    for name in (ACTOR_NAME,'source_gate.py','transition.py',WRAPPER,*PROJECTORS):
        path=HERE/name
        assert path.read_bytes()==v['git']('show',tip+':'+PACKAGE+name)
    assert v['git']('show',args.revision+':'+A.SOURCE)==(HERE/ACTOR_NAME).read_bytes()
    for name in ('transition212.py','source_gate.py','dispatch212.py'):
        assert (DONOR/name).read_bytes()==v['git']('show',tip+':'+PREFIX+DONOR.name+'/'+name)
    return tip,HERE/'source_gate.py'


def controls(args,h):
    assert args.controls==GATE['BASE_DIR']/'qualified-controls.json'
    reference=A.ref(args.controls,args.controls_sha)
    document=h['bound'](reference)
    assert document['schema']==GATE['SCHEMA']
    assert document['private']==GATE['PRIVATE'] and document['restored']==GATE['RESTORED']
    assert document['publication_authorized'] is document['admission_issued'] is False
    required=GATE['KEYS']
    assert set(document['scope_bindings'])==required
    return reference,document['scope_bindings']


def deployment(stage, scope, actor, gate, service):
    assert sha(actor) == ACTOR and sha(gate) == scope["source_gate"]["sha256"] and sha(service) == A.PRIOR[A.DISPATCH]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    body = encoded(scope)
    command = f"ExecStart=/usr/bin/python3 -IB {PREVIOUS / 'verify-private.py'} dispatch {A.PRIOR[SCOPE]}\n"
    assert service.endswith(command.encode()) and service.count(b"ExecStart=") == 1
    replacement = command.replace(str(PREVIOUS), str(NEW)).replace(A.PRIOR[SCOPE], sha(body))
    rows = {"verify-private.py": (actor, 0o400), "source-gate.py": (gate, 0o400),
            SCOPE: (body, 0o400), A.DISPATCH: (service[:-len(command)] + replacement.encode(), 0o444)}
    for name,expected in PROJECTORS.items():
        data=(HERE/name).read_bytes()
        assert sha(data)==expected
        rows[name]=(data,0o400)
    assert scope['controller_projection']==A.ref(NEW/'account_controller.py',A.PROJECTOR_SHA)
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


def checked_original(path, digest):
    # The live UID 1000 actor reads only its own plan through this root-owned group.
    if path != RUNTIME / "runner-plan.json":
        return A.checked(path, digest)
    assert digest == RUNNER
    identity = IDENTITY
    assert path.resolve(strict=True) == path and stamp(path.lstat()) == identity
    with path.open("rb") as reader:
        assert stamp(os.fstat(reader.fileno())) == identity
        assert sha(reader.read(identity[6]+1)) == digest
        assert stamp(os.fstat(reader.fileno())) == identity
    assert stamp(path.lstat()) == identity
    return A.ref(path, digest)


def preceding(h,links):
    watcher=h['bound'](WATCHER)
    reg=h['bound'](REGISTRATION)
    original=A.ref(OLD/A.WATCH_LEAF,A.V1[A.WATCH_LEAF])
    assert watcher['private_verification_installed']==reg['private_verification_installed']==original
    assert watcher['registration']==REGISTRATION and watcher['watcher']['OnSuccess']==A.DISPATCH
    if EPOCH==212:
        assert ORIGINAL==OLD_GATE['ORIGINAL'] and OLD==OLD_GATE['OLD'] and PREVIOUS==OLD_GATE['NEW']
        previous=OLD_GATE['evidence'](h,PREVIOUS_REF['sha256'])
        refs=previous['additive_references']
        assert refs['verified_installation']==PREVIOUS_REF and refs['qualified_controls']==GATE['PRIOR_REF']
        assert refs['registration']==REGISTRATION and refs['watcher']==WATCHER
        assert refs['prior_installation']==original
        installation=h['bound'](refs['installation'])
        assert installation["previous_link"]["target"]==str(OLD/A.DISPATCH)
        assert installation["replacement_link"]["target"]==str(PREVIOUS/A.DISPATCH)
        assert installation["retained_link"]==str(OLD_GATE['BACKUP'])
        if links:
            assert link_id(OLD_GATE['BACKUP'],OLD/A.DISPATCH)==installation['previous_link']
            assert link_id(SYSTEM/A.COLLECTION,OLD/A.COLLECTION)==installation['collection_link']
            OLD_GATE['preceding'](h,True)
        return installation
    assert OLD==PREVIOUS and original==ORIGINAL
    installation=h['bound'](PREVIOUS_REF)
    assert installation==dict(scope=ORIGINAL,actor=A.ref(OLD/'verify-private.py',A.V1['verify-private.py']),
        units={k:A.ref(OLD/k,A.V1[k]) for k in (A.DISPATCH,A.COLLECTION)},
        source_revision='cd6d0ea26eb68f57e05fd2f46d91688e8fde720c',admission_issued=False,publication_authorized=False)
    if links:link_id(SYSTEM/A.COLLECTION,OLD/A.COLLECTION)
    return installation


def unchanged_link(h,previous):
    record=preceding(h,True)
    if EPOCH==212:assert previous==record['replacement_link']
    return previous


def preserved(h):
    directory(OLD, 0o555)
    A.unused()
    protected = {OLD / name: digest for name, digest in A.V1.items()}
    if EPOCH==212:
        directory(PREVIOUS,0o555)
        protected.update({PREVIOUS/name:digest for name,digest in A.PRIOR.items()})
    preceding(h,True)
    protected.update({RUNTIME / "cadence-registration.json": A.REGISTRATION,
                      RUNTIME / "terminal-watcher.json": A.WATCH,
                      RUNTIME / "startup-release.json": STARTUP})
    reg = h["bound"](REGISTRATION)
    for key in ("profile", "guard_plan", "runner_plan", "admission", "guard_release_fit"):
        protected[Path(reg[key]["path"])] = reg[key]["sha256"]
    protected[Path(h["bound"](ORIGINAL)["roster_release"]["path"])] = A.RELEASE
    result = {}
    for path, digest in protected.items():
        initial = list(stamp(path.lstat()))
        result[str(path)] = dict(sha256=checked_original(path, digest)["sha256"], identity=initial)
        assert list(stamp(path.lstat())) == initial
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


def active(v, h):
    """Check both unchanged owners and the newest guard on each side of the exchange."""
    assert not os.path.lexists(RUNTIME / "terminal.json")
    A.unused()
    reg = h["bound"](REGISTRATION)
    watcher = h["bound"](WATCHER)
    assert (watcher["unit"], reg["unit"]) == (v["WATCHER"], v["PRODUCER"])
    assert reg["guard_plan"] == h["reference"](RUNTIME / "guard-plan.json")
    timer = h["bound"](A.ref(RUNTIME / "startup-release.json", STARTUP))["timer"]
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
            expected.update(watcher["watcher"])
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
    assert (unit == A.COLLECTION and folder == OLD) or (unit == A.DISPATCH and folder in (PREVIOUS, NEW))
    assert props["User"] in ("", "0", "root") and props["RuntimeMaxUSec"] in ("3min", "180s", "180000000")
    required = dict(LoadState="loaded", DropInPaths="", Type="exec", TasksMax="64", KillMode="control-group",
                    Restart="no", NoNewPrivileges="yes", PrivateNetwork="yes", AllowedCPUs=ADMIN, MemorySwapMax="0",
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


def validate_scope(scope, builds, release, old):
    A.validate_pair(scope, builds, release)
    assert scope['worker_collector']==A.ref(A.V/WORKER_COLLECTOR/'accepted-build.json',A.COLLECTOR)
    assert (scope['collector']==scope['worker_collector'])==(EPOCH==266)
    assert scope["previous_dispatch"]==PREVIOUS_REF
    assert scope['restored']==scope['published']==GATE['RESTORED']
    assert scope['private']==GATE['PRIVATE']
    GATE['exact'](scope['qualified'],GATE['BASE_DIR']/'qualified-controls.json')
    assert scope["worker_scope"] == ORIGINAL and scope["reader"] == old["reader"]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    assert scope["registration"] == REGISTRATION and scope["watcher"] == WATCHER
    assert scope["source_gate"]==A.ref(NEW/"source-gate.py",sha((HERE/"source_gate.py").read_bytes()))
    assert scope["verifier_unit"] == A.UNIT and scope["verifier_cpus"] == VERIFIER
    assert scope["producer"] == old["producer"] and scope["guarded_replay_profile"] == old["guarded_replay_profile"]


def compiler_drains(h,scope):
    checks=[(scope[r],scope['drains'][r]) for r in GATE['ROLES']]
    new=GATE['previous'](h['bound'])
    assert scope['donor_controls']==GATE['PRIOR_REF']
    assert scope['collector']==new['collector'] and scope['drains']['collector']==new['drains']['collector']
    checks.extend((new[r],new['drains'][r]) for r in BUILDS)
    prior_gate=OLD_GATE['GATE']
    joint=h['bound'](new['donor_controls'])['scope_bindings']
    checks.extend((joint[k],joint['drains'][k]) for k in BUILDS)
    first=h['bound'](joint['donor_controls'])['scope_bindings']
    checks.extend((first[k],first['drains'][k]) for k in BUILDS)
    donor=h['bound'](first['donor_controls'])['scope_bindings']
    checks.extend((donor[label+r],donor[label+'drains'][r]) for label in ('','staged_') for r in ('native','fleet'))
    prior_collector=h['bound'](new['source_policy'])['worker_collector']
    assert (joint if EPOCH==212 else new)['collector']==scope['worker_collector']
    assert prior_collector['acceptance']['sha256']==prior_gate['COLLECTOR']
    checks.append((prior_collector['acceptance'],prior_collector['drain']))
    checks.append((prior_gate['FLEET_DONOR']['acceptance'],prior_gate['FLEET_DONOR']['drain']))
    assert len(checks)==len({ref['sha256'] for ref,_ in checks})==18
    return checks


def make_scope(args,v,old,release,control_ref,bindings,gate_bytes):
    assert args.revision==GATE['PRIVATE'] and args.published==GATE['RESTORED']
    assert set(bindings)==GATE['KEYS'] and bindings['donor_controls']==GATE['PRIOR_REF']
    GATE['exact'](control_ref,GATE['BASE_DIR']/'qualified-controls.json')
    new=dict(epoch=EPOCH,controller_projection=A.ref(NEW/"account_controller.py",A.PROJECTOR_SHA),previous_dispatch=PREVIOUS_REF,schema=SCHEMA+"-v1",
        actor=A.ref(NEW/'verify-private.py',ACTOR),source_gate=A.ref(NEW/'source-gate.py',sha(gate_bytes)),
        worker_actor=old['actor'],worker_scope=ORIGINAL,worker_collector=release['native_builds']['collector'],
        registration=REGISTRATION,watcher=WATCHER,
        handback_unit=A.DISPATCH,collection_unit=A.COLLECTION,verifier_unit=A.UNIT,
        verifier_cpus=VERIFIER,reader=old['reader'],private=args.revision,published=args.published,
        admission_issued=False,publication_authorized=False,producer=v['PRODUCER'],
        guarded_replay_profile=old['guarded_replay_profile'],qualified=control_ref,restored=args.published,**bindings)
    return new


def prepare_data(args,v,h):
    tip,gate=verify_sources(v,args)
    old,release=A.prior(v,h)
    baseline=preserved(h)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert release['boot_id']==boot
    control_ref,bindings=controls(args,h)
    actor=(HERE/ACTOR_NAME).read_bytes();gate_bytes=gate.read_bytes()
    new=make_scope(args,v,old,release,control_ref,bindings,gate_bytes)
    builds={role:h['bound'](new[role]) for role in BUILDS}
    selected_release=h['bound'](new['roster_release'])
    validate_scope(new,builds,selected_release,old)
    roster,original=A.qualify(v,h,new,GATE)
    assert original==old and roster==builds['native']['artifact']
    # Authenticate actual compiler clean drains before a dispatch-only installation.
    checks=compiler_drains(h,new)
    for accepted,drain_ref in checks:
        body=h['bound'](accepted);drain=h['bound'](drain_ref)
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
        assert drain['build']==body['native_build'] and drain['launch']==body['launch']
        assert drain['invocation_id']==body['invocation_id'] and drain['pid1_success']==body['pid1_success']
        h['drained'](drain['unit'])
        assert h['clean_success'](drain['unit'],body['invocation_id'],boot.replace('-',''))==body['pid1_success']
    reader=v['plan']()
    assert reader['reader']==old['reader'] and reader['tip']==tip and reader['compiled_paths']==77
    assert h['bound'](WATCHER)['artifact']==release[LABEL]['collector']
    assert len(h['bound'](release['native_builds']['collector'])['source_hashes'])==COLLECTOR_INPUTS
    assert v['git']('rev-parse','origin/account-updates').decode().strip()==tip and preserved(h)==baseline
    rows,plan=deployment(args.stage,new,actor,gate_bytes,(PREVIOUS/A.DISPATCH).read_bytes())
    proof=dict(schema=SCHEMA+"-prepared-v1",boot_id=boot,
        stage=str(args.stage),checked_tip=tip,private=args.revision,published=args.published,
        source_operator=sha(Path(__file__).read_bytes()),collector=release['native_builds']['collector'],
        protected=baseline,controls_binding=control_ref,controls=bindings,
        worker_scope=ORIGINAL,prior_installation=PREVIOUS_REF,
        scope=A.ref(NEW/SCOPE,sha(rows[SCOPE][0])),reader=reader['reader'],
        plan=A.ref(args.stage/'deployment-plan.json',sha(encoded(plan))),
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
    assert old["target"] == str(PREVIOUS / A.DISPATCH) and new["target"] == str(NEW / A.DISPATCH)
    assert old["device"] == new["device"] and old["inode"] != new["inode"]
    if active_link == old and backup == new:
        return "pending"
    assert active_link == new and backup == old
    return "exchanged"


def layout(intent):
    current = os.readlink(LINK)
    assert current in (str(NEW / A.DISPATCH), str(PREVIOUS / A.DISPATCH))
    backup = PREVIOUS if current == str(NEW / A.DISPATCH) else NEW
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
    return dict(schema=SCHEMA+"-installation-v1",
                scope=proof["scope"], actor=A.ref(NEW / "verify-private.py", ACTOR),
                worker_scope=ORIGINAL, prior_installation=proof["prior_installation"],
                registration=REGISTRATION, watcher=WATCHER, prepared=prepared, seal=seal,
                previous_link=previous, replacement_link=replacement, retained_link=str(BACKUP),
                collection_link=collection, units={A.DISPATCH: A.ref(NEW / A.DISPATCH, proof["service_sha256"]),
                                                  A.COLLECTION: A.ref(OLD / A.COLLECTION, A.V1[A.COLLECTION])},
                publication_authorized=False, unit_started_by_operator=False, admission_issued=False,
                requires_confirmation=str(NEW / "verified-installation.json"))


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
        collection = link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION)
        path = NEW / "installation.json"
        if os.path.lexists(path):
            receipt = h["reference"](path)
            saved = h["bound"](receipt)
            intent = installation_record(proof, prepared, seal, saved["previous_link"], saved["replacement_link"], collection)
            assert saved == intent
            unchanged_link(h,intent["previous_link"])
        else:
            managers(v, h, PREVIOUS)
            previous = unchanged_link(h,link_id(LINK, PREVIOUS / A.DISPATCH))
            if not os.path.lexists(BACKUP):
                os.symlink(NEW / A.DISPATCH, BACKUP)
                sync(SYSTEM)
            # A crash between exclusive symlink creation and the intent record
            # leaves just the expected, unused root link. Any other target fails.
            replacement = link_id(BACKUP, NEW / A.DISPATCH)
            intent = installation_record(proof, prepared, seal, previous, replacement, collection)
            # Stage this binding first so that an immediate watcher trigger always has its input.
            receipt = h["publish"](path, intent)
        if layout(intent) == "pending":
            managers(v, h, PREVIOUS)
            no_attempt(h)
            assert active(v, h)["process_start_ticks"] == before["process_start_ticks"]
            exchange(intent)
        assert layout(intent) == "exchanged"
        h["run"]("systemctl", "daemon-reload")
        effective = managers(v, h, NEW)
        assert A.installed(v, h, proof["scope"]) == intent
        assert link_id(SYSTEM / A.COLLECTION, OLD / A.COLLECTION) == collection
        assert layout(intent) == "exchanged"
        no_attempt(h)
        assert preserved(h) == proof["protected"] and checked_package(v, h, rows, plan, proof, prepared) == seal
        assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == proof["checked_tip"]
        after = active(v, h)
        assert before["process_start_ticks"] == after["process_start_ticks"] and before["timer"] == after["timer"]
        complete = dict(schema=SCHEMA+"-verified-installation-v1",
                        installation=receipt, registration=REGISTRATION, scope=proof["scope"], prepared=prepared,
                        seal=seal, prior_installation=proof["prior_installation"], managers=effective,
                        before=before, after=after, worker_scope=ORIGINAL, watcher=WATCHER,
                        switched=True, original_link_retained=True, original_files_unchanged=True,
                        installed_tip=proof["checked_tip"],
                        unit_started_by_operator=False, publication_authorized=False, admission_issued=False)
        return h["publish"](NEW / "verified-installation.json", complete)


def report_fields(doc, prepared, installation, refs):
    """Project recorded manager state only. A later worker may already have run."""
    assert prepared["schema"] == SCHEMA+"-prepared-v1"
    assert prepared["private"] == GATE["PRIVATE"] and prepared["published"] == GATE["RESTORED"]
    assert prepared["publication_authorized"] is prepared["admission_issued"] is False
    for name in ("scope","worker_scope","prior_installation","registration","watcher"):
        assert prepared[name] == doc[name] == refs[name]
    assert set(doc["managers"]) == {A.DISPATCH, A.COLLECTION}
    assert doc["before"]["process_start_ticks"] == doc["after"]["process_start_ticks"]
    assert doc["before"]["timer"] == doc["after"]["timer"]
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        validate_handler(doc["managers"][unit], unit, folder, refs["scope"]["sha256"])
    assert installation == installation_record(prepared, refs["prepared"], refs["seal"],
        installation["previous_link"], installation["replacement_link"], installation["collection_link"])
    assert switch_layout(installation, installation["replacement_link"], installation["previous_link"]) == "exchanged"
    assert installation["collection_link"]["target"] == str(OLD / A.COLLECTION)
    assert installation["retained_link"] == str(BACKUP)
    links = {k:installation[k] for k in ("previous_link","replacement_link","collection_link","retained_link")}
    return dict(schema=SCHEMA+"-report-v1", prior_custody_mapping={},
                additive_references=refs, managers=doc["managers"], links=links, protected=prepared["protected"],
                controls=prepared["controls"], installed_tip=doc["installed_tip"],
                installed_only=True, publication_authorized=False)


def evidence(h, digest):
    """Authenticate the additive historical chain without asking PID 1 for current status."""
    root = A.ref(NEW / "verified-installation.json", GATE["hex_id"](digest,64))
    doc = h["bound"](root)
    assert doc["schema"] == SCHEMA+"-verified-installation-v1"
    assert doc["switched"] is doc["original_link_retained"] is doc["original_files_unchanged"] is True
    assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
    refs = dict(verified_installation=root, installation=h["reference"](NEW / "installation.json"),
                scope=h["reference"](NEW / SCOPE), prior_installation=PREVIOUS_REF,
                worker_scope=ORIGINAL, registration=REGISTRATION, watcher=WATCHER, seal=h["reference"](NEW / CATALOG),
                prepared=doc["prepared"])
    for k, value in refs.items():
        if k != "verified_installation":
            assert doc[k] == value
    prepared = h["bound"](doc["prepared"])
    assert prepared["source_operator"] == sha(Path(__file__).read_bytes())
    GATE["hex_id"](doc["installed_tip"],40)
    GATE["hex_id"](prepared["checked_tip"],40)
    assert refs["prepared"]["path"] == str(Path(prepared["stage"]) / "prepared.json")
    approved = GATE["exact"](prepared["controls_binding"],GATE["BASE_DIR"]/"qualified-controls.json")
    assert h["bound"](approved)==dict(schema=GATE["SCHEMA"],private=GATE["PRIVATE"],restored=GATE["RESTORED"],
        scope_bindings=prepared["controls"],admission_issued=False,publication_authorized=False)
    assert set(prepared["controls"])==GATE["KEYS"]
    assert set(prepared["controls"]["drains"])==set(GATE["ROLES"])|{"collector"}
    approved_refs = [v for k,v in prepared["controls"].items() if k!="drains"]
    approved_refs.extend(prepared["controls"]["drains"].values())
    assert all(h["reference"](v["path"])==v for v in approved_refs)
    reg,old=h["bound"](REGISTRATION),h["bound"](ORIGINAL)
    assert reg["invocation_id"]==A.PRODUCER_IID and h["bound"](WATCHER)["watcher"]["InvocationID"]==A.WATCHER_IID
    critical={str(OLD/name):value for name,value in A.V1.items()}
    if EPOCH==212:critical.update({str(PREVIOUS/name):digest for name,digest in A.PRIOR.items()})
    preceding(h,False)
    critical.update({r["path"]:r["sha256"] for r in (REGISTRATION,WATCHER,old["roster_release"],
        A.ref(RUNTIME/"startup-release.json",STARTUP),*[reg[k] for k in ("profile","guard_plan","runner_plan","admission","guard_release_fit")])})
    assert critical=={p:row["sha256"] for p,row in prepared["protected"].items()}
    for path, row in prepared["protected"].items():
        checked_original(Path(path), row["sha256"])
        assert list(stamp(Path(path).lstat())) == row["identity"]
    for name, digest in A.V1.items():
        assert prepared["protected"][str(OLD / name)]["sha256"] == digest
    installation = h["bound"](refs["installation"])
    assert installation["previous_link"]["target"]==str(PREVIOUS/A.DISPATCH)
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        assert h["reference"](folder / unit) == installation["units"][unit]
    scope = h["bound"](refs["scope"])
    assert scope["worker_collector"]==prepared["collector"]
    refs["worker_collector"]=prepared["collector"]
    assert {k:scope[k] for k in GATE['KEYS']}==prepared['controls']
    for role in BUILDS:
        assert scope[role] == prepared["controls"][role]
        refs[role] = scope[role]
    refs["roster_release"] = scope["roster_release"]
    assert refs["roster_release"] == prepared["controls"]["roster_release"]
    assert scope['qualified']==approved and scope['restored']==scope['published']==GATE['RESTORED']
    validate_scope(scope, {k: h["bound"](refs[k]) for k in BUILDS},
                   h["bound"](refs["roster_release"]), h["bound"](ORIGINAL))
    gate=(HERE/"source_gate.py").read_bytes()
    assert scope["source_gate"]==A.ref(NEW/"source-gate.py",sha(gate))
    rows,plan=deployment(Path(prepared["stage"]),scope,(HERE/ACTOR_NAME).read_bytes(),
                         gate,(PREVIOUS/A.DISPATCH).read_bytes())
    assert prepared["plan"]==A.ref(Path(prepared["stage"])/"deployment-plan.json",sha(encoded(plan)))
    assert h["bound"](prepared["plan"])==plan
    verify_seal(rows, plan, h["bound"](refs["seal"]))
    for name,(body,mode) in rows.items():
        A.checked(NEW/name,sha(body))
        assert stat.S_IMODE((NEW/name).lstat().st_mode)==mode
    refs["qualified_controls"]=approved
    assert all(h["reference"](ref["path"]) == ref for ref in refs.values())
    return report_fields(doc,prepared,installation,refs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cli = parser.add_subparsers(dest="action", required=True)
    for op in ("prepare", "install"):
        command = cli.add_parser(op)
        command.add_argument("--controls", type=Path, required=True)
        command.add_argument("--controls-sha",required=True)
        command.add_argument("--stage", type=Path, required=True)
        command.add_argument("--revision", required=True)
        command.add_argument("--published", required=True)
        if op == "install":
            command.add_argument("--prepared-sha", required=True)
    cli.add_parser("evidence").add_argument("--installation-sha", required=True)
    args = parser.parse_args()
    assert os.geteuid() == 0
    v = A.original()
    h = v["helper"]()
    if args.action == "evidence":
        assert re.fullmatch("[a-f0-9]{64}", args.installation_sha)
        return evidence(h, args.installation_sha)
    assert args.stage.is_absolute() and args.stage.resolve() == args.stage
    assert args.stage.is_relative_to(PRIVATE)
    assert re.fullmatch("[0-9a-f]{64}",args.controls_sha)
    if args.action == "install":
        assert re.fullmatch("[a-f0-9]{64}", args.prepared_sha)
    else:
        assert not os.path.lexists(NEW) and not os.path.lexists(args.stage)
    rows, plan, proof = prepare_data(args, v, h)
    proof["service_sha256"] = sha(rows[A.DISPATCH][0])
    if args.action == "prepare":
        return persist(h, args.stage, rows, plan, proof)
    return install(v, h, args, rows, plan, proof)
