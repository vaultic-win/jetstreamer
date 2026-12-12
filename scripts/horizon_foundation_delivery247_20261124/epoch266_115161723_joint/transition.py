"""Prepare and install a dispatch-only E266 transition for one unused verification handoff."""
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
ACTOR = "86fdb7f8fec23351dc36537168b3d2df0f71a473db7544c5ebefc56bdeac1b1b"
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
STARTUP = "577b5559ac36b2d90c4f947e9e10cae8c39598b661f86f6a449cf28bb06cc847"
PREFIX = "scripts/horizon_foundation_delivery247_20261124/"
JOINT = PREFIX + "epoch229_230_joint_controls_v1008/"
ROUTE = PREFIX + "epoch230_99698428_retained_v3/"
SYSTEM = Path("/run/systemd/system")
PRIVATE = Path("/home/ubuntu/.jetstreamer-private")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


assert sha((HERE / "dispatch.py").read_bytes()) == ACTOR
A = SimpleNamespace(**runpy.run_path(str(HERE / "dispatch.py")))
OLD, NEW, RUNTIME = A.STATE, A.NEW, A.RUNTIME
LINK = SYSTEM / A.DISPATCH
BACKUP = SYSTEM / ("." + A.DISPATCH + ".before-joint-" + A.V1[A.DISPATCH])
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
ORIGINAL = A.ref(OLD / SCOPE, A.V1[SCOPE])
REGISTRATION = A.ref(RUNTIME / "cadence-registration.json", A.REGISTRATION)
WATCHER = A.ref(RUNTIME / "terminal-watcher.json", A.WATCH)


def verify_sources(v, tree, private, published):
    """Check the frozen checkout before loading the same audit used by the compiler driver."""
    git = v["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    assert tree.parent == PRIVATE and tree.resolve(strict=True) == tree
    assert re.fullmatch("[0-9a-f]{40}", private) and re.fullmatch("[0-9a-f]{40}", published)
    for left, right in ((private, published), (published, tip)):
        git("merge-base", "--is-ancestor", left, right)
    for file in ("transition.py", "dispatch.py"):
        path = HERE / file
        assert path.resolve(strict=True) == path
        assert path.read_bytes() == git("show", f"{tip}:" + str(Path(A.SOURCE).with_name(file)))
    for folder in (JOINT, ROUTE):
        for path in (tree / folder).glob("*.py"):
            assert path.resolve(strict=True) == path
            name = folder + path.name
            assert git("show", f"{private}:{name}") == path.read_bytes() == git("show", f"{tip}:{name}")
    gate = tree / ROUTE / "source_gate.py"
    assert sha(gate.read_bytes()) == A.GATE
    assert git("show", private + ":" + A.SOURCE) == (HERE / "dispatch.py").read_bytes()
    return tip, gate


def build_links(kind, packet, docs, refs, kit, private, donor):
    b, drain = docs["accepted-build.json"], docs["verified-drain.json"]
    launch, admit, proof = docs["launch.json"], docs["admission.json"], docs["output/build.json"]
    unit = "qa-foundation-" + kit.name.removeprefix("horizon") + ".service"
    owner = launch["owner"]
    iid = owner["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}", iid) and owner["ControlGroup"] == "/system.slice/" + unit
    assert owner["AllowedCPUs"] == "0-3" and owner["MemoryMax"] == str(6 << 30) and owner["MemorySwapMax"] == "0"
    assert b["source_revision"] == private and b["tests_passed"] is True
    assert b["invocation_id"] == proof["invocation_id"] == drain["invocation_id"] == iid
    assert b["pid1_success"] == drain["pid1_success"] and b["pid1_success"].startswith("s=")
    assert drain["physically_drained"] is True and drain["unit"] == admit["unit"] == unit
    assert b["launch"] == drain["launch"] == refs["launch.json"]
    assert b["native_build"] == drain["build"] == refs["output/build.json"]
    assert launch["admission"] == proof["admission"] == refs["admission.json"]
    assert admit["roster_release"] == donor and admit["actor"] == refs["build.py"]
    assert admit["source"] == refs["sources.json"]
    assert b["artifact"] == proof["artifact"] and b["additional_exact_tests"] == proof["additional_exact_tests"]
    assert all(d["publication_authorized"] is False for d in (b, drain, proof, admit))
    if kind == "collector":
        assert proof["compiled_checkout"] == proof["final_checkout"] == private
        assert b["compiled_depfiles"] == proof["per_depfile_source_inputs"]
        assert b["source_hashes"] == proof["source_inputs"] and b["retained_tests"] == proof["tests"]
        assert proof["source_manifest"] == refs["sources.json"]
    else:
        assert proof["inputs"] == refs["sources.json"] and proof["source_revision"] == private
        assert b == dict(proof, launch=refs["launch.json"], native_build=refs["output/build.json"],
                         pid1_success=drain["pid1_success"])
    assert set(packet["acceptance"]["additional_exact_tests"]) <= set(b["additional_exact_tests"])
    return unit, iid


def check_registry(registry, actual, refs, release, prior, selectors):
    expected = list(dict.fromkeys(prior["selectors"] + selectors))
    assert len(expected) == 99 + len(selectors) and A.SELECTOR in selectors
    assert registry == dict(schema=prior["schema"], source_revision=actual["source_revision"],
                            native_source_revision=actual["source_revision"], native_acceptance=refs["native"],
                            native_launch=actual["launch"], native_release=release, selectors=expected,
                            compiled_input_count=len(actual["source_hashes"]), fleet_test_execution_claimed=False)
    for name in expected:
        assert "test " + name + " ... ok" in actual["additional_exact_tests"][name].splitlines()


def compilation(h, args, boot):
    c = runpy.run_path(str(args.build_tree / JOINT / "contract.py"))
    assert c["TREE"] == args.build_tree
    audit = c["current"](args.revision, args.published, None, audit=True)
    assert audit["suites"][-1] == c["R"].E266_SUITE
    evidence = {}
    actual = {}
    refs = {}
    d = c["D"]
    for kind, packet in audit["packets"].items():
        kit = A.V / (c["R"].TAG + "-" + kind)
        files = {f: h["reference"](kit / f) for f in ("accepted-build.json", "verified-drain.json", "launch.json",
                 "admission.json", "output/build.json", "build.py", "sources.json")}
        docs = {f: h["bound"](r) for f, r in files.items() if f != "build.py"}
        b = docs["accepted-build.json"]
        unit, iid = build_links(kind, packet, docs, files, kit, args.revision, d.pins()["release"])
        h["drained"](unit)
        assert h["clean_success"](unit, iid, boot) == b["pid1_success"]
        assert b["artifact"] == h["reference"](b["artifact"]["path"])
        assert d.passed(packet["acceptance"]) <= d.passed(docs["output/build.json"])
        count = audit["compare_compiled"](kind, packet["acceptance"], b, args.revision)
        actual[kind] = b
        refs[kind] = files["accepted-build.json"]
        evidence[kind] = dict(acceptance=refs[kind], drain=files["verified-drain.json"], artifact=b["artifact"],
                              entries=count, exact=len(b["additional_exact_tests"]), invocation=iid)
    release = h["reference"](Path(refs["native"]["path"]).parent / "native-roster-release.json")
    registry = h["reference"](Path(refs["fleet"]["path"]).parent / "native-registry-tests.json")
    assert registry == actual["fleet"]["native_registry_test_prerequisite"]
    tests = [r["selector"] for r in audit["contract"]["result"]["additional_exact_tests"]["native"]]
    check_registry(h["bound"](registry), actual["native"], refs, release, d.bound(d.pins()["registry"]), tests)
    return dict(controls=evidence, release=release, registry=registry, ledger=audit["request"]["ledger_sha256"],
                fixtures=audit["request"]["fixtures"])


def deployment(stage, scope, actor, gate, service):
    assert sha(actor) == ACTOR and sha(gate) == A.GATE and sha(service) == A.V1[A.DISPATCH]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    body = encoded(scope)
    command = f"ExecStart=/usr/bin/python3 -IB {OLD / 'verify-private.py'} dispatch {A.V1[SCOPE]}\n"
    assert service.endswith(command.encode()) and service.count(b"ExecStart=") == 1
    replacement = command.replace(str(OLD), str(NEW)).replace(A.V1[SCOPE], sha(body))
    rows = {"verify-private.py": (actor, 0o400), "source-gate.py": (gate, 0o400),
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


def preserved(h):
    directory(OLD, 0o555)
    A.unused()
    protected = {OLD / name: digest for name, digest in A.V1.items()}
    protected.update({RUNTIME / "cadence-registration.json": A.REGISTRATION,
                      RUNTIME / "terminal-watcher.json": A.WATCH,
                      RUNTIME / "startup-release.json": STARTUP})
    reg = h["bound"](REGISTRATION)
    for key in ("dispatch_release", "profile", "guard_plan"):
        protected[Path(reg[key]["path"])] = reg[key]["sha256"]
    protected[Path(h["bound"](ORIGINAL)["roster_release"]["path"])] = A.RELEASE
    result = {}
    for path, digest in protected.items():
        initial = list(stamp(path.lstat()))
        result[str(path)] = dict(sha256=A.checked(path, digest)["sha256"], identity=initial)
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
    assert (unit == A.COLLECTION and folder == OLD) or (unit == A.DISPATCH and folder in (OLD, NEW))
    assert props["User"] in ("", "0", "root") and props["RuntimeMaxUSec"] in ("3min", "180s", "180000000")
    required = dict(LoadState="loaded", DropInPaths="", Type="exec", TasksMax="64", KillMode="control-group",
                    Restart="no", NoNewPrivileges="yes", PrivateNetwork="yes", AllowedCPUs="63", MemorySwapMax="0",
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
        v["checked_unit_link"](unit, folder, props["FragmentPath"], digest)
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
    assert scope["worker_scope"] == ORIGINAL and scope["reader"] == old["reader"]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    assert scope["registration"] == REGISTRATION and scope["watcher"] == WATCHER
    assert scope["verifier_unit"] == A.UNIT and scope["verifier_cpus"] == [56, 57]
    assert scope["producer"] == old["producer"] and scope["guarded_replay_profile"] == old["guarded_replay_profile"]


def prepare_data(args, v, h):
    tip, gate = verify_sources(v, args.build_tree, args.revision, args.published)
    old, release = A.prior(v, h)
    baseline = preserved(h)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["boot_id"] == boot
    controls = compilation(h, args, boot.replace("-", ""))
    actor = (HERE / "dispatch.py").read_bytes()
    new = dict(schema="foundation-epoch266-115161723-joint-dispatch-v1",
               actor=A.ref(NEW / "verify-private.py", ACTOR), worker_scope=ORIGINAL, registration=REGISTRATION,
               watcher=WATCHER, handback_unit=A.DISPATCH, collection_unit=A.COLLECTION,
               verifier_unit=A.UNIT, verifier_cpus=[56, 57], reader=old["reader"],
               native=controls["controls"]["native"]["acceptance"], fleet=controls["controls"]["fleet"]["acceptance"],
               roster_release=controls["release"], private=args.revision, published=args.published,
               admission_issued=False, publication_authorized=False, producer=v["PRODUCER"],
               guarded_replay_profile=old["guarded_replay_profile"])
    validate_scope(new, {k: h["bound"](new[k]) for k in ("native", "fleet")}, h["bound"](new["roster_release"]), old)
    roster, original = A.qualify(v, h, new, runpy.run_path(str(gate)))
    assert original == old and roster == controls["controls"]["native"]["artifact"]
    reader = v["plan"]()
    assert reader["reader"] == old["reader"] and reader["tip"] == tip and reader["compiled_paths"] == 77
    assert h["bound"](WATCHER)["artifact"] == release["retained266_115161723"]["collector"]
    assert len(h["bound"](release["native_builds"]["collector"])["source_hashes"]) == 127
    assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == tip and preserved(h) == baseline
    rows, plan = deployment(args.stage, new, actor, gate.read_bytes(), (OLD / A.DISPATCH).read_bytes())
    proof = dict(schema="foundation-epoch266-115161723-joint-dispatch-prepared-v1", boot_id=boot,
                 stage=str(args.stage), checked_tip=tip, private=args.revision, published=args.published,
                 source_operator=sha(Path(__file__).read_bytes()), collector=release["native_builds"]["collector"],
                 protected=baseline, controls=controls, worker_scope=ORIGINAL, prior_installation=h["reference"](OLD / "installation.json"),
                 scope=A.ref(NEW / SCOPE, sha(rows[SCOPE][0])), reader=reader["reader"],
                 plan=A.ref(args.stage / "deployment-plan.json", sha(encoded(plan))),
                 registration=REGISTRATION, watcher=WATCHER, publication_authorized=False, admission_issued=False)
    return rows, plan, proof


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
    assert old["target"] == str(OLD / A.DISPATCH) and new["target"] == str(NEW / A.DISPATCH)
    assert old["device"] == new["device"] and old["inode"] != new["inode"]
    if active_link == old and backup == new:
        return "pending"
    assert active_link == new and backup == old
    return "exchanged"


def layout(intent):
    current = os.readlink(LINK)
    assert current in (str(NEW / A.DISPATCH), str(OLD / A.DISPATCH))
    backup = OLD if current == str(NEW / A.DISPATCH) else NEW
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
    return dict(schema="foundation-epoch266-115161723-joint-dispatch-installation-v1",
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
        else:
            v["installed_units"](h, ORIGINAL["sha256"])
            managers(v, h, OLD)
            previous = link_id(LINK, OLD / A.DISPATCH)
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
            managers(v, h, OLD)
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
        complete = dict(schema="foundation-epoch266-115161723-joint-dispatch-verified-installation-v1",
                        installation=receipt, registration=REGISTRATION, scope=proof["scope"], prepared=prepared,
                        seal=seal, prior_installation=proof["prior_installation"], managers=effective,
                        before=before, after=after, worker_scope=ORIGINAL, watcher=WATCHER,
                        switched=True, original_link_retained=True, original_files_unchanged=True,
                        installed_tip=proof["checked_tip"],
                        unit_started_by_operator=False, publication_authorized=False, admission_issued=False)
        return h["publish"](NEW / "verified-installation.json", complete)


def evidence(h, digest):
    """Authenticate the additive historical chain without asking PID 1 for current status."""
    root = A.ref(NEW / "verified-installation.json", digest)
    doc = h["bound"](root)
    assert doc["schema"] == "foundation-epoch266-115161723-joint-dispatch-verified-installation-v1"
    assert doc["switched"] is doc["original_link_retained"] is doc["original_files_unchanged"] is True
    assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
    refs = dict(verified_installation=root, installation=h["reference"](NEW / "installation.json"),
                scope=h["reference"](NEW / SCOPE), prior_installation=A.ref(OLD / "installation.json", A.V1["installation.json"]),
                worker_scope=ORIGINAL, registration=REGISTRATION, watcher=WATCHER, seal=h["reference"](NEW / CATALOG),
                prepared=doc["prepared"])
    for k, value in refs.items():
        if k != "verified_installation":
            assert doc[k] == value
    prepared = h["bound"](doc["prepared"])
    for path, row in prepared["protected"].items():
        A.checked(Path(path), row["sha256"])
        assert list(stamp(Path(path).lstat())) == row["identity"]
    for name, digest in A.V1.items():
        assert prepared["protected"][str(OLD / name)]["sha256"] == digest
    installation = h["bound"](refs["installation"])
    assert installation == installation_record(prepared, refs["prepared"], refs["seal"],
        installation["previous_link"], installation["replacement_link"], installation["collection_link"])
    assert switch_layout(installation, installation["replacement_link"], installation["previous_link"]) == "exchanged"
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        assert h["reference"](folder / unit) == installation["units"][unit]
        validate_handler(doc["managers"][unit], unit, folder, doc["scope"]["sha256"])
    scope = h["bound"](refs["scope"])
    for role in ("native", "fleet"):
        assert scope[role] == prepared["controls"]["controls"][role]["acceptance"]
        refs[role] = scope[role]
    refs["roster_release"] = scope["roster_release"]
    assert refs["roster_release"] == prepared["controls"]["release"]
    validate_scope(scope, {k: h["bound"](refs[k]) for k in ("native", "fleet")},
                   h["bound"](refs["roster_release"]), h["bound"](ORIGINAL))
    A.checked(NEW / "verify-private.py", ACTOR)
    A.checked(NEW / "source-gate.py", A.GATE)
    assert all(h["reference"](ref["path"]) == ref for ref in refs.values())
    return dict(schema="foundation-epoch266-115161723-joint-dispatch-report-v1", prior_custody_mapping={},
                additive_references=refs, installed_only=True, publication_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cli = parser.add_subparsers(dest="action", required=True)
    for op in ("prepare", "install"):
        command = cli.add_parser(op)
        command.add_argument("--build-tree", type=Path, required=True)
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
    assert args.stage.is_relative_to(PRIVATE) and not args.stage.is_relative_to(args.build_tree)
    if args.action == "install":
        assert re.fullmatch("[a-f0-9]{64}", args.prepared_sha)
    else:
        assert not os.path.lexists(NEW) and not os.path.lexists(args.stage)
    rows, plan, proof = prepare_data(args, v, h)
    proof["service_sha256"] = sha(rows[A.DISPATCH][0])
    if args.action == "prepare":
        return persist(h, args.stage, rows, plan, proof)
    return install(v, h, args, rows, plan, proof)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
