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
ACTOR = "d2c8ccf3543ffcd70d5c72f85436f4f1ed3116253e70ac61bbabc2fbc00bc7c6"
if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("212","231","264","266"):
        raise SystemExit("Select the retained epoch 212, 231, 264 or 266 before the action")
    EPOCH = sys.argv.pop(1)
assert EPOCH in ("212","231","264","266")
SEALER = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
GUARD = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
OLD_COLLECTOR_COUNT = {"212":145,"231":151,"264":139,"266":149}[EPOCH]
PROTECTED_COUNT = {"212":23,"231":20,"264":32,"266":23}[EPOCH]
PREFIX = "scripts/horizon_foundation_delivery247_20261124/"
GATE_PATH = PREFIX + "epoch264_114149276_startup3/source_gate.py"
BUILD = "137005b5d119a094697f2d06bbfde1a354d8e09f"
RESTORED = "8302d1af7ccecca5f2a3a4a92916a0bcd73bd287"
OPERATOR = "902d1e4933596f1a349530bd7a50ecb65a60130b"
LEDGER = "20a9b36e92c77487d78b41623881bf16eadb51a366f256db59f0d2d42ac2c62c"
REGISTRY_SHA = "277f7bb9e34602bc56ecfd5114059e9803b6130257b10da60c227360e8c4079e"
PROJECTOR = "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994"
KIT = "horizon229-99001853-controls-v1029-dec13-v1-"
PREPARED = "7f3c2566d5fc9ade09aeae02cfab0ff629918c143a48ca5db854dfd7cdca9fd4"
AGGREGATE = "549474f82c83be044853c94cb835701d932927e516b0c6bae38c642ba022950e"
SYSTEM = Path("/run/systemd/system")
PRIVATE = Path("/home/ubuntu/.jetstreamer-private")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


assert sha((HERE / "dispatch.py").read_bytes()) == ACTOR
A = SimpleNamespace(**runpy.run_path(str(HERE / "dispatch.py"), init_globals={"EPOCH": EPOCH}))
OLD, NEW, RUNTIME = A.STATE, A.NEW, A.RUNTIME
REPLACED = A.PREVIOUS
assert KIT == A.KIT and EPOCH == A.EPOCH
ledger = HERE / "predecessors.json"
assert ledger.resolve(strict=True) == ledger and sha(ledger.read_bytes()) == LEDGER
PREDECESSOR = json.loads(ledger.read_bytes())[EPOCH]
A.ORIGINAL_FILES, A.BEFORE = PREDECESSOR["original"], PREDECESSOR["replaced"]
A.PRODUCER_IID, A.WATCHER_IID = A.L["producer_invocation"], A.L["watcher_invocation"]
A.REGISTRATION, A.WATCH, A.RELEASE = A.L["registration"], A.L["watch"], A.L["release"]
STARTUP = A.L.get("startup")
LINK = SYSTEM / A.DISPATCH
BACKUP = SYSTEM / ("." + A.DISPATCH + ".before-after229-" + A.BEFORE[A.DISPATCH])
SCOPE = "dispatch-scope.json"
CATALOG = "deployment-seal-receipt.json"
ORIGINAL = A.ref(OLD / SCOPE, A.ORIGINAL_FILES[SCOPE])
REGISTRATION = A.ref(RUNTIME / "cadence-registration.json", A.REGISTRATION)
WATCHER = A.ref(RUNTIME / "terminal-watcher.json", A.WATCH)
REPLACED_SCOPE = A.ref(REPLACED/SCOPE,A.BEFORE[SCOPE])
REPLACED_INSTALL = A.ref(REPLACED/"installation.json", A.BEFORE["installation.json"])
assert (REGISTRATION, WATCHER) == (PREDECESSOR["registration"], PREDECESSOR["watcher"])
CONTROLS = PRIVATE / "foundation229-99001853-controls-operator-v1029b-dec13" / PREFIX / "joint_dispatch_229_controls_v1"
OPERATORS = {
    "prepare.py": "f2e18ae9442f893e7df38b35ccf374baa5de2593b8cb08c7375b39ef9b1c5c5b",
    "review.py": "f3470ef8040d380025a05d1af0d9777d3c1053c8907804add54df1c7421d0714",
    "activation.py": "505f7cae7a7ba2f712e9a1304ddf042b80d0493996b5252ce503f79d8baf973b",
}


def compiler_sources():
    for name, digest in OPERATORS.items():
        path = CONTROLS / name
        assert path.resolve(strict=True) == path and sha(path.read_bytes()) == digest


compiler_sources()
R = runpy.run_path(str(CONTROLS / "review.py"))
assert R["BUILD"] == BUILD and R["RESTORED"] == RESTORED and R["ORIGINAL"] == A.DONOR
assert R["PROJECT"] == PROJECTOR and R["STEM"] + "-" == KIT and R["ACTOR"] == ACTOR
ALIASES, ADDITIONS, CHECKS = R["aliases"], R["additions"], R["checks"]
PREVIOUS = {k:A.ref(R["kit_for"](k)/"accepted-build.json", R["parent"]["INPUTS"][k][0]) for k in A.ROLES}
SELECTED = {k:A.additional(k, R["pinned"](Path(r["path"]), r["sha256"]), CHECKS)
            for k,r in PREVIOUS.items()}
DONOR_RELEASE = A.ref(R["RELEASE"], R["RELEASE_SHA"])
DONOR_REGISTRY = A.ref(R["kit_for"]("fleet")/"native-registry-tests.json", R["FLEET_REGISTRY_SHA"])
KITS_DIRECTORY = R["BASE"]
KITS_DOCUMENT = KITS_DIRECTORY / "prepared-kits.json"


def verify_sources(v, tree, private, published):
    """Require exact private and restored source plus the published operator."""
    git = v["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    assert tree == R["TREE"]
    assert tree.resolve(strict=True) == tree
    assert subprocess.check_output(["git","-c","safe.directory="+str(tree),"-C",str(tree),"rev-parse","HEAD"],
                                   timeout=60).decode().strip() == private == BUILD
    assert published == RESTORED and re.fullmatch("[a-f0-9]{40}", tip)
    for left,right in ((private,published),(published,tip),(A.RESTORED,tip),(OPERATOR,tip)):
        git("merge-base", "--is-ancestor", left, right)
    for name in ("transition.py", "dispatch.py", "predecessors.json", "combined_evidence.py"):
        path = HERE / name
        assert path.resolve(strict=True) == path
        assert path.read_bytes() == git("show", tip + ":" + str(Path(A.SOURCE).with_name(name)))
    assert sha(ledger.read_bytes()) == LEDGER
    assert git("show", private + ":" + A.SOURCE) == (tree / A.SOURCE).read_bytes() == (HERE / "dispatch.py").read_bytes()
    compiler_sources()
    for name, digest in OPERATORS.items():
        path = PREFIX + CONTROLS.name + "/" + name
        for revision in (OPERATOR, tip):
            assert sha(git("show", revision + ":" + path)) == digest
    assert git("rev-parse", "origin/account-updates").decode().strip() == tip
    gate = tree / GATE_PATH
    assert sha(gate.read_bytes()) == A.GATE and gate.resolve(strict=True) == gate
    for revision in {private,published,tip}:
        assert git("show", revision + ":" + GATE_PATH) == gate.read_bytes()
    return tip, gate


def passed(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return set().union(*(passed(row) for row in value))
    if not isinstance(value, str):
        return set()
    return {m[1] for line in value.splitlines() if (m := re.fullmatch(r"test (\S+) \.\.\. ok", line))}


def maps(kind, old, new):
    assert old["source_revision"] == A.DONOR and old["tests_passed"] is True
    assert new["source_revision"] == BUILD and new["tests_passed"] is True
    assert not old["publication_authorized"] and not new["publication_authorized"]
    rows = new["source_hashes"]
    assert A.check_compiled(kind,new,old,ALIASES,ADDITIONS,CHECKS)
    if kind != "collector":
        assert rows[A.SOURCE] == ACTOR and rows[A.REGISTRY] == REGISTRY_SHA
    else:
        assert A.SOURCE not in rows and A.REGISTRY not in rows
    assert passed(old) <= passed(new)
    tests = new["additional_exact_tests"]
    extra = {item["name"] for item in SELECTED[kind]}
    assert tests.keys() == old["additional_exact_tests"].keys() | extra
    assert len(tests) == dict(native=216,collector=368,fleet=73)[kind]
    for selector, text in tests.items():
        assert "test " + selector + " ... ok" in text.splitlines()
        assert "1 passed; 0 failed; 0 ignored" in text
    return len(rows)


def build_links(kind, before, docs, refs, kit):
    assert kind in PREVIOUS and kit == A.V / (KIT + kind)
    b, drain = docs["accepted-build.json"], docs["verified-drain.json"]
    launch, admit, proof = docs["launch.json"], docs["admission.json"], docs["output/build.json"]
    unit = "qa-foundation-" + kit.name.removeprefix("horizon") + ".service"
    owner = launch["owner"]
    iid = owner["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}", iid) and owner["ControlGroup"] == "/system.slice/" + unit
    assert int(owner["MainPID"]) > 1
    assert owner["AllowedCPUs"] == "8-11" and owner["MemoryMax"] == str(6 << 30) and owner["MemorySwapMax"] == "0"
    assert b["source_revision"] == BUILD and b["tests_passed"] is True
    assert b["invocation_id"] == proof["invocation_id"] == drain["invocation_id"] == iid
    assert b["pid1_success"] == drain["pid1_success"] and b["pid1_success"].startswith("s=")
    assert drain["physically_drained"] is True and drain["unit"] == admit["unit"] == unit
    assert b["launch"] == drain["launch"] == refs["launch.json"]
    assert b["native_build"] == drain["build"] == refs["output/build.json"]
    assert launch["admission"] == proof["admission"] == refs["admission.json"]
    assert admit["roster_release"] == DONOR_RELEASE and admit["actor"] == refs["build.py"]
    assert admit["source"] == refs["sources.json"]
    fit = admit["fit"]
    assert fit["cpus"] == [8,9,10,11] and fit["siblings"] == [72,73,74,75]
    assert fit["ram_bytes"] == 6 << 30 and fit["persistent_bytes"] == 128 << 20
    assert set(fit["margins"]) == {"hard_ram", "available_ram", "disk"} and min(fit["margins"].values()) >= 0
    assert admit["private_tmpfs_bytes"] == 1 << 30
    assert admit["duration_seconds"] == (240 if kind == "fleet" else 180)
    assert b["artifact"] == proof["artifact"] and b["additional_exact_tests"] == proof["additional_exact_tests"]
    assert Path(b["artifact"]["path"]) == kit / "output" / Path(before["artifact"]["path"]).name
    assert all(d["publication_authorized"] is False for d in (b, drain, proof, admit))
    if kind == "collector":
        assert proof["producer_admitted"] is False
        assert proof["source_manifest"] == refs["sources.json"]
        assert proof["compiled_checkout"] == proof["final_checkout"] == BUILD
        assert all("test result: ok." in out and "0 failed;" in out and "running 0 tests" not in out
                   for out in proof["tests"])
        assert b == dict(schema="foundation-epoch230-joint-native-build-acceptance-v1",invocation_id=iid,
                         tests_passed=True,source_revision=BUILD,native_build=refs["output/build.json"],
                         artifact=proof["artifact"],source_hashes=proof["source_inputs"],retained_tests=proof["tests"],
                         additional_exact_tests=proof["additional_exact_tests"],compiled_depfiles=proof["per_depfile_source_inputs"],
                         launch=refs["launch.json"],pid1_success=drain["pid1_success"],publication_authorized=False)
    else:
        assert proof["inputs"] == refs["sources.json"] and proof["source_revision"] == BUILD
        assert b == dict(proof, launch=refs["launch.json"], native_build=refs["output/build.json"], pid1_success=drain["pid1_success"])
    seal = docs[CATALOG]
    assert seal["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert seal["destination"] == str(kit) and seal["publication_authorized"] is False and seal["sealer_sha256"] == SEALER
    assert len(seal["members"]) == 4 and all(m["mode"] == "0444" for m in seal["members"])
    assert all(seal[k] is False for k in ("remote_mutations","r2_mutations","replay_launch_authorized"))
    assert refs["account_controller.py"]["sha256"] == PROJECTOR
    assert {r["name"]:r["sha256"] for r in seal["members"]} == {
        k:refs[k]["sha256"] for k in ("build.py","sources.json","account_controller.py","admit.py")}
    count = maps(kind,before,b)
    return unit, iid, count


def check_registry(registry, actual, refs, release, prior):
    expected = prior["selectors"] + [item["name"] for item in SELECTED["native"]]
    assert len(set(expected)) == len(expected) == 177
    assert registry == dict(schema=prior["schema"], source_revision=BUILD,
                            native_source_revision=BUILD, native_acceptance=refs["native"],
                            native_launch=actual["launch"], native_release=release, selectors=expected,
                            compiled_input_count=345, fleet_test_execution_claimed=False)
    for name in expected:
        assert "test " + name + " ... ok" in actual["additional_exact_tests"][name].splitlines()


def prepared_kits(digest):
    assert digest == PREPARED
    return A.ref(KITS_DOCUMENT, digest)


def authenticate_kits(h, packet, approved):
    # Bind all emitted files to the exact published operator and genuine preflight.
    compiler_sources()
    generator = runpy.run_path(str(CONTROLS/"prepare.py"))
    assert generator["BASE"] == KITS_DIRECTORY
    preflight = approved["native"]["preflight"]
    assert all(row["preflight"] == preflight for row in approved.values())
    assert generator["R"]["preflight_proof"](preflight["sha256"]) == preflight
    files, report = generator["generated"](preflight,True)
    assert report["aggregate_sha256"] == AGGREGATE
    assert len(files) == 19 and packet == prepared_kits(report["prepared"])
    assert json.loads(files["prepared-kits.json"]) == approved
    for name, body in files.items():
        A.checked(KITS_DIRECTORY/name,sha(body))
    return report


def compiler_plan(kind, approved, before, current, unit, seal, spec):
    selectors = SELECTED[kind]
    assert approved["unit"] == unit and approved["kit"] == str(A.V / (KIT + kind))
    assert approved["source_revision"] == BUILD and approved["published_revision"] == RESTORED
    assert approved["worktree"] == str(R["TREE"])
    assert approved["plan"] == A.ref(KITS_DIRECTORY/kind/"deployment-plan.json", seal["plan_sha256"])
    assert approved["admission_release"] == DONOR_RELEASE and approved["donor_acceptance"] == PREVIOUS[kind]
    assert approved["maximum_seconds"] == (240 if kind == "fleet" else 180)
    assert approved["physical_cpus"] == [8,9,10,11] and approved["excluded_siblings"] == [72,73,74,75]
    assert approved["memory_bytes"] == 6 << 30 and approved["persistent_bytes"] == 128 << 20
    assert approved["additional_tests"] == selectors
    collector = kind == "collector"
    sources = spec["source_paths" if collector else "sources"]
    assert current["source_hashes"].items() <= sources.items()
    assert spec["revision" if collector else "source_revision"] == BUILD
    assert approved["preflight"] == R["preflight_document"](R["ACTUAL_PREFLIGHT"])
    if not collector:
        assert spec["additional_env"]["JETSTREAMER_EPOCH231_99958116_PREFLIGHT_SHA256"] == R["parent"]["ACTUAL_PREFLIGHT"]
    vectors,dependencies = (5,56) if collector else (3,34)
    assert len(spec["commands"]) == vectors and len(spec["dependency_hashes"]) == dependencies
    assert approved["descriptor"] == dict(sources=len(sources), vectors=vectors, dependencies=dependencies)
    assert len(sources) == dict(native=4070, collector=4096, fleet=4080)[kind]
    assert len(before["additional_exact_tests"]) == A.OLD_SELECTORS[kind]


def compilation(h, args, boot):
    evidence, actual, refs = {}, {}, {}
    packet = prepared_kits(args.kits_sha)
    approved = h["bound"](packet)
    assert approved.keys() == PREVIOUS.keys()
    report = authenticate_kits(h,packet,approved)
    donor = h["bound"](DONOR_RELEASE)
    assert donor["source_revision"] == A.DONOR and donor["build"] == PREVIOUS["native"]
    assert donor["producer_admitted"] is donor["publication_authorized"] is False
    digests = dict(native=args.native_sha, collector=args.collector_sha, fleet=args.fleet_sha)
    for kind, prior in PREVIOUS.items():
        before = h["bound"](prior)
        kit = A.V / (KIT + kind)
        names = ("accepted-build.json","verified-drain.json","launch.json","admission.json","output/build.json",
                 "build.py","sources.json","account_controller.py","admit.py",CATALOG)
        files = {f:h["reference"](kit / f) for f in names}
        assert files["accepted-build.json"]["sha256"] == digests[kind]
        docs = {f:h["bound"](r) for f,r in files.items() if f.endswith(".json") and f != "sources.json"}
        b = docs["accepted-build.json"]
        unit, iid, count = build_links(kind, before, docs, files, kit)
        compiler_plan(kind, approved[kind], before, b, unit, docs[CATALOG], h["bound"](files["sources.json"]))
        plan = h["bound"](approved[kind]["plan"])
        assert plan["destination"]==str(kit) and len(plan["members"])==4
        for member in plan["members"]:
            assert member["sha256"]==files[member["name"]]["sha256"]
        h["drained"](unit)
        assert h["clean_success"](unit,iid,boot) == b["pid1_success"]
        assert b["artifact"] == h["reference"](b["artifact"]["path"])
        actual[kind] = b
        refs[kind] = files["accepted-build.json"]
        evidence[kind] = dict(acceptance=refs[kind], drain=files["verified-drain.json"], artifact=b["artifact"],
                              entries=count, exact=len(b["additional_exact_tests"]), invocation=iid, seal=files[CATALOG])
    assert len({b["invocation_id"] for b in actual.values()})==3
    release = h["reference"](A.V / (KIT+"native") / "native-roster-release.json")
    registry = h["reference"](A.V / (KIT+"fleet") / "native-registry-tests.json")
    assert registry == actual["fleet"]["native_registry_test_prerequisite"]
    assert h["bound"](PREVIOUS["fleet"])["native_registry_test_prerequisite"] == DONOR_REGISTRY
    check_registry(h["bound"](registry),actual["native"],refs,release,h["bound"](DONOR_REGISTRY))
    return dict(controls=evidence,release=release,registry=registry,ledger=LEDGER,
                previous=PREVIOUS,previous_release=DONOR_RELEASE,previous_registry=DONOR_REGISTRY,compiler_plan=packet,report=report)


def deployment(stage, scope, actor, gate, service):
    assert sha(actor) == ACTOR and sha(gate) == A.GATE and sha(service) == A.BEFORE[A.DISPATCH]
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    body = encoded(scope)
    command = f"ExecStart=/usr/bin/python3 -IB {REPLACED / 'verify-private.py'} dispatch {A.BEFORE[SCOPE]}\n"
    assert service.endswith(command.encode()) and service.count(b"ExecStart=") == 1
    replacement = command.replace(str(REPLACED), str(NEW)).replace(A.BEFORE[SCOPE], sha(body))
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


def preserved(h, unused=True):
    for folder in {OLD, REPLACED}:
        directory(folder, 0o555)
    assert A.capture(h, unused) == PREDECESSOR
    protected = {OLD / name: digest for name, digest in A.ORIGINAL_FILES.items()}
    protected.update({REPLACED / name:digest for name,digest in A.BEFORE.items()})
    if EPOCH == "264":
        older = A.earlier()
        directory(older["PREVIOUS"], 0o555)
        protected.update({older["PREVIOUS"] / name:digest for name,digest in older["BEFORE"].items()})
        protected[older["PRODUCER_PATH_264"]] = older["PRODUCER_RELEASE_264"]
    protected.update({RUNTIME / "cadence-registration.json": A.REGISTRATION,
                      RUNTIME / "terminal-watcher.json": A.WATCH})
    reg = h["bound"](REGISTRATION)
    keys = ["admission", "profile", "guard_plan", "guard_release_fit"]
    if EPOCH == "231":
        keys.extend(["launch_token", "node_plan", "producer_control_release",
                     "startup_scope", "startup_bootstrap_proof", "active_guard"])
    else:
        protected[RUNTIME / "startup-release.json"] = STARTUP
    for key in keys:
        protected[Path(reg[key]["path"])] = reg[key]["sha256"]
    protected[Path(h["bound"](ORIGINAL)["roster_release"]["path"])] = A.RELEASE
    assert len(protected) == PROTECTED_COUNT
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


def watcher_properties(record):
    assert record["ActiveState"] == "active" and record["InvocationID"] == A.WATCHER_IID
    assert int(record["MainPID"]) > 1
    expected = dict(AllowedCPUs=A.ADMIN, OnSuccess=A.DISPATCH, MemoryMax=str(2<<30),
                    MemorySwapMax="0", MainPID=record["MainPID"], InvocationID=A.WATCHER_IID, ActiveState="active")
    if EPOCH == "231":
        assert record == {k:expected[k] for k in ("MainPID", "InvocationID", "ActiveState")}
    else:
        assert record == expected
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
        A.check_231(v, h, PREDECESSOR)
        timer = timer_231(reg, plan, h["bound"](reg["launch_token"]), h["bound"](reg["active_guard"]))
    else:
        startup = h["bound"](A.ref(RUNTIME / "startup-release.json", STARTUP))
        verify_startup(reg, startup, plan)
        timer = startup["timer"]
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


def validate_scope(scope, builds, release, old):
    assert scope["predecessor"] == PREDECESSOR and scope["previous_release"] == DONOR_RELEASE
    A.validate_controls(scope, builds, release, old)
    assert scope["worker_scope"] == ORIGINAL and scope["reader"] == old["reader"]
    assert all(re.fullmatch(r"[a-f0-9]{64}",scope[k]["sha256"]) for k in ("native", "collector", "fleet", "roster_release"))
    assert scope["private"] == BUILD and scope["published"] == RESTORED and scope["previous"] == PREVIOUS
    for k in PREVIOUS:
        assert scope[k] == A.ref(A.V/(KIT+k)/"accepted-build.json",scope[k]["sha256"])
    assert scope["roster_release"] == A.ref(A.V/(KIT+"native")/"native-roster-release.json",scope["roster_release"]["sha256"])
    assert scope["actor"] == A.ref(NEW / "verify-private.py", ACTOR)
    assert scope["registration"] == REGISTRATION and scope["watcher"] == WATCHER
    assert scope["verifier_unit"] == A.UNIT and scope["verifier_cpus"] == A.CPUS
    assert scope["producer"] == old["producer"] and scope["guarded_replay_profile"] == old["guarded_replay_profile"]


def render_scope(args, v, old, controls):
    new = dict(schema=f"foundation-epoch{EPOCH}-after229-dispatch-v1", predecessor=PREDECESSOR,
               replaced_installation=REPLACED_INSTALL, replaced_scope=REPLACED_SCOPE,
               admin_cpu=int(A.ADMIN), runtime_seconds=A.L["seconds"],
               actor=A.ref(NEW / "verify-private.py", ACTOR), worker_scope=ORIGINAL, registration=REGISTRATION,
               prior_installation=A.ref(OLD / "installation.json", A.ORIGINAL_FILES["installation.json"]), previous_release=DONOR_RELEASE,
               watcher=WATCHER, handback_unit=A.DISPATCH, collection_unit=A.COLLECTION,
               verifier_unit=A.UNIT, verifier_cpus=A.CPUS, reader=old["reader"], collector=controls["controls"]["collector"]["acceptance"],
               native=controls["controls"]["native"]["acceptance"], fleet=controls["controls"]["fleet"]["acceptance"],
               roster_release=controls["release"], previous=PREVIOUS, private=args.revision, published=args.published,
               admission_issued=False, publication_authorized=False, producer=v["PRODUCER"],
               guarded_replay_profile=old["guarded_replay_profile"])
    return new


def prepare_data(args, v, h):
    tip, gate = verify_sources(v, args.build_tree, args.revision, args.published)
    old, release = A.prior(v, h, PREDECESSOR)
    baseline = preserved(h)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert release["boot_id"] == boot
    controls = compilation(h, args, boot.replace("-", ""))
    actor = (HERE / "dispatch.py").read_bytes()
    new = render_scope(args, v, old, controls)
    validate_scope(new, {k: h["bound"](new[k]) for k in PREVIOUS}, h["bound"](new["roster_release"]), old)
    roster, original = A.qualify(v, h, new, runpy.run_path(str(gate)))
    assert original == old and roster == controls["controls"]["native"]["artifact"]
    reader = v["plan"]()
    assert reader["reader"] == old["reader"] and reader["tip"] == tip and reader["compiled_paths"] == 77
    assert len(reader["scope_paths"]) == 28
    assert h["bound"](WATCHER)["artifact"] == release[A.L["old_role"]]["collector"]
    assert len(h["bound"](release["native_builds"]["collector"])["source_hashes"]) == OLD_COLLECTOR_COUNT
    assert v["git"]("rev-parse", "origin/account-updates").decode().strip() == tip and preserved(h) == baseline
    rows, plan = deployment(args.stage, new, actor, gate.read_bytes(), (REPLACED / A.DISPATCH).read_bytes())
    proof = dict(schema=f"foundation-epoch{EPOCH}-after229-dispatch-prepared-v1", boot_id=boot,
                 replaced_installation=REPLACED_INSTALL, replaced_scope=REPLACED_SCOPE,
                 stage=str(args.stage), checked_tip=tip, private=args.revision, published=args.published,
                 source_operator=sha(Path(__file__).read_bytes()), collector=release["native_builds"]["collector"],
                 protected=baseline, controls=controls, original_links=original_links(args, h), worker_scope=ORIGINAL, prior_installation=h["reference"](OLD / "installation.json"),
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
    return dict(schema=f"foundation-epoch{EPOCH}-after229-dispatch-installation-v1",
                scope=proof["scope"], actor=A.ref(NEW / "verify-private.py", ACTOR),
                replaced_installation=REPLACED_INSTALL, replaced_scope=REPLACED_SCOPE,
                worker_scope=ORIGINAL, prior_installation=proof["prior_installation"],
                registration=REGISTRATION, watcher=WATCHER, prepared=prepared, seal=seal,
                previous_link=previous, replacement_link=replacement, retained_link=str(BACKUP),
                collection_link=collection, units={A.DISPATCH: A.ref(NEW / A.DISPATCH, proof["service_sha256"]),
                                                  A.COLLECTION: A.ref(OLD / A.COLLECTION, A.ORIGINAL_FILES[A.COLLECTION])},
                publication_authorized=False, unit_started_by_operator=False, admission_issued=False,
                requires_confirmation=str(NEW / "verified-installation.json"))


def predecessor_links(h, dispatch, collection):
    """Authenticate each retained link back to the first worker installation."""
    assert dispatch["target"] == str(REPLACED / A.DISPATCH)
    assert collection["target"] == str(OLD / A.COLLECTION)
    if EPOCH == "231":
        assert REPLACED_SCOPE == ORIGINAL and REPLACED == OLD
    else:
        previous = h["bound"](REPLACED_INSTALL)
        assert previous["replacement_link"] == dispatch and previous["collection_link"] == collection
        ancestor, files = OLD, A.ORIGINAL_FILES
        if EPOCH == "264":
            older = A.earlier()
            ancestor, files = older["PREVIOUS"], older["BEFORE"]
            early = h["bound"](A.ref(ancestor/"installation.json",files["installation.json"]))
            assert early["replacement_link"] == previous["previous_link"]
            assert early["collection_link"] == collection
            initial = SYSTEM / ("." + A.DISPATCH + ".before-after212-" + A.ORIGINAL_FILES[A.DISPATCH])
            assert early["retained_link"] == str(initial) and initial != BACKUP
            assert link_id(initial, OLD/A.DISPATCH) == early["previous_link"]
        assert previous["replaced_scope"] == A.ref(ancestor/SCOPE,files[SCOPE])
        assert previous["replaced_installation"] == A.ref(ancestor/"installation.json",files["installation.json"])
        backup = SYSTEM / ("." + A.DISPATCH + ".before-after231-" + files[A.DISPATCH])
        assert previous["retained_link"] == str(backup) and backup != BACKUP
        assert link_id(backup, ancestor/A.DISPATCH) == previous["previous_link"]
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
            assert saved["scope"] == ORIGINAL and saved["actor"] == A.ref(OLD / "verify-private.py", A.ORIGINAL_FILES["verify-private.py"])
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
        complete = dict(schema=f"foundation-epoch{EPOCH}-after229-dispatch-verified-installation-v1",
                        replaced_installation=REPLACED_INSTALL,replaced_scope=REPLACED_SCOPE,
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
    assert doc["schema"] == f"foundation-epoch{EPOCH}-after229-dispatch-verified-installation-v1"
    assert doc["registration"] == REGISTRATION and doc["watcher"] == WATCHER
    assert doc["switched"] is doc["original_link_retained"] is doc["original_files_unchanged"] is True
    assert doc["publication_authorized"] is doc["admission_issued"] is doc["unit_started_by_operator"] is False
    refs = dict(verified_installation=root, installation=h["reference"](NEW / "installation.json"),
                scope=h["reference"](NEW / SCOPE), prior_installation=A.ref(OLD / "installation.json", A.ORIGINAL_FILES["installation.json"]),
                replaced_installation=REPLACED_INSTALL,replaced_scope=REPLACED_SCOPE,
                worker_scope=ORIGINAL, registration=REGISTRATION, watcher=WATCHER, seal=h["reference"](NEW / CATALOG),
                prepared=doc["prepared"])
    for k, value in refs.items():
        if k != "verified_installation":
            assert doc[k] == value
    prepared = h["bound"](doc["prepared"])
    packet = prepared["controls"]["compiler_plan"]
    assert packet == prepared_kits(packet["sha256"]) and h["bound"](packet).keys() == PREVIOUS.keys()
    assert prepared["replaced_scope"]==REPLACED_SCOPE and prepared["replaced_installation"]==REPLACED_INSTALL
    assert prepared["controls"]["report"]["prepared"]==packet["sha256"]
    assert prepared["controls"]["ledger"] == LEDGER
    assert prepared["controls"]["previous_release"] == DONOR_RELEASE
    assert prepared["controls"]["previous_registry"] == DONOR_REGISTRY
    assert doc["before"]["process_start_ticks"] == doc["after"]["process_start_ticks"]
    assert doc["before"]["timer"] == doc["after"]["timer"]
    assert prepared["scope"] == refs["scope"] and prepared["prior_installation"] == refs["prior_installation"]
    assert prepared["source_operator"] == sha(Path(__file__).read_bytes())
    assert len(prepared["protected"]) == PROTECTED_COUNT
    for path, row in prepared["protected"].items():
        A.checked(Path(path), row["sha256"])
        assert list(stamp(Path(path).lstat())) == row["identity"]
    for name, digest in A.ORIGINAL_FILES.items():
        assert prepared["protected"][str(OLD / name)]["sha256"] == digest
    for name,digest in A.BEFORE.items():
        assert prepared["protected"][str(REPLACED/name)]["sha256"]==digest
    assert preserved(h, unused=False) == prepared["protected"]
    installation = h["bound"](refs["installation"])
    assert installation["previous_link"] == prepared["original_links"]["dispatch"]
    assert installation["collection_link"] == prepared["original_links"]["collection"]
    assert installation == installation_record(prepared, refs["prepared"], refs["seal"],
        installation["previous_link"], installation["replacement_link"], installation["collection_link"])
    assert switch_layout(installation, installation["replacement_link"], installation["previous_link"]) == "exchanged"
    for unit, folder in ((A.DISPATCH, NEW), (A.COLLECTION, OLD)):
        assert h["reference"](folder / unit) == installation["units"][unit]
        validate_handler(doc["managers"][unit], unit, folder, doc["scope"]["sha256"])
    scope = h["bound"](refs["scope"])
    for role in PREVIOUS:
        assert scope[role] == prepared["controls"]["controls"][role]["acceptance"]
        refs[role] = scope[role]
    refs["roster_release"] = scope["roster_release"]
    assert refs["roster_release"] == prepared["controls"]["release"]
    validate_scope(scope, {k: h["bound"](refs[k]) for k in PREVIOUS},
                   h["bound"](refs["roster_release"]), h["bound"](ORIGINAL))
    A.checked(NEW / "verify-private.py", ACTOR)
    A.checked(NEW / "source-gate.py", A.GATE)
    assert all(h["reference"](ref["path"]) == ref for ref in refs.values())
    return dict(schema=f"foundation-epoch{EPOCH}-after229-dispatch-report-v1", prior_custody_mapping={},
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
        command.add_argument("--kits-sha", required=True)
        command.add_argument("--native-sha", required=True)
        command.add_argument("--collector-sha", required=True)
        command.add_argument("--fleet-sha", required=True)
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
    assert all(re.fullmatch("[a-f0-9]{64}",d) for d in (args.native_sha, args.collector_sha, args.fleet_sha, args.kits_sha))
    assert args.stage.is_absolute() and args.stage.resolve() == args.stage
    assert args.stage.parent == KITS_DIRECTORY
    assert re.fullmatch("install-"+EPOCH+"-v[1-9][0-9]*", args.stage.name)
    if args.action == "install":
        assert re.fullmatch("[a-f0-9]{64}", args.prepared_sha)
    else:
        assert not os.path.lexists(NEW) and not os.path.lexists(args.stage)
    rows, plan, proof = prepare_data(args, v, h)
    proof["service_sha256"] = sha(rows[A.DISPATCH][0])
    if args.action == "prepare":
        assert unused_original(v, h) == proof["original_links"]
        assert preserved(h) == proof["protected"]
        return persist(h, args.stage, rows, plan, proof)
    return install(v, h, args, rows, plan, proof)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
