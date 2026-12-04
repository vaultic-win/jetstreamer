"""Stage the private epoch 166 native artifacts through slot 72,057,246."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

PRIVATE = Path("/home/sol/.jetstreamer-private")
REPO = PRIVATE / "anza-166-native-to-72057246-20261203"
WORKSPACE = Path(__file__).resolve().parents[2]
SCRIPTS = Path(__file__).resolve().parent
sys.path[:0] = [str(SCRIPTS), str(WORKSPACE / "scripts/horizon_epoch170_checkpoint_suffix")]

import capture_enrollment as cap
from following_prepare import git, need, read, reference, save, seal
from mixed_assembly170_enrollment import cpu_headroom, native_limits
from next166_bootstrap import SCOPES
from next166_enrollment import AFTER_72050466
from next166_preflight import preflight
from next_checkpoint166_72050466_inputs import BOOT, END, PREVIEW, UNIT

PLAN = {
    "path": str(PRIVATE / "anza-epoch166-72057246-native-plan-published-v1/NATIVE_PLAN.json"),
    "sha256": "998ffd48faeb167673b03d8caaf6ca1b91a1a9304055eccaf5cf5a290b3e4d91",
}
NATIVE_REVISION = "f924324efdcac55cbd1f9989d1ef51a5e77ccbcc"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
REPRICED_CAP = 236 << 30
REPRICE_SUFFIX = "-236g-v1"
PRIOR_BUILDS = {
    "guard": ("guard-retry-v2/GUARD_BUILD.json", "def9032763d7b5ddcbabd37cc52861df346742c5c5914e722e0b229693e157f8"),
    "owner": ("owner/OWNER_BUILD.json", "70774ceffea31e76f207035fb818c6e1888e17cdb1237728e2214309be5b4839"),
}
REPRICE_SHA = "3a016e9455f6d01c7cb92f5b2b18ca3d58c2280060403df348ebe4dbe0b25639"
CURRENT_GUARD_MAIN = Path("scripts/horizon_cold166_20261120_v1/guard/guard_main.rs")
CURRENT_GUARD_MAIN_SHA = "3e3b8aaa5a84c82cb1627b27ac9ca8bff3fdd0f0b20119f3c975d558feff6d43"
REPRICED_SOURCES = {
    Path("scripts/horizon_epoch166_bounded_reproduction/admission.rs"),
    Path("scripts/horizon_epoch166_bounded_reproduction/next_checkpoint.rs"),
    Path("scripts/horizon_epoch166_guard_recovery_20261121_v1/incident_guard.rs"),
}
ROLE_CFG = {
    "gate": "epoch166_after_72050466",
    "guard": 'feature="epoch166-after-72050466"',
    "owner": "epoch166_after_72050466",
}


def checked_plan():
    plan = read(PLAN)
    need(plan["source_root"] == str(REPO) and plan["source"] == NATIVE_REVISION
         and plan["preview"] == PREVIEW and (plan["run_start"], plan["run_end"]) == (BOOT + 1, END)
         and plan["producer"] == UNIT and not plan["replay_launched"] and not plan["compilation_run"],
         "different native staging plan")
    need(git(REPO, "rev-parse", "HEAD").decode().strip() == NATIVE_REVISION,
         "different native build checkout")
    git(REPO, "merge-base", "--is-ancestor", NATIVE_REVISION, "origin/account-updates")
    for pin in (plan["preview"], plan["corrected_predecessor_unit"], plan["producer_member"],
                plan["predecessor_guard_qualification"]):
        need(reference(pin["path"]) == pin, "changed staging evidence " + pin["path"])
    member = Path(plan["producer_member"]["path"])
    need(member.name == UNIT, "input seal must name the successor producer")
    for role, data in plan["roles"].items():
        prior = read(data["prior_build"])
        bundle = read(data["prior_bundle"])
        need(prior["pid1"]["MESSAGE_ID"] == SUCCESS
             and prior["pid1"]["INVOCATION_ID"] == prior["invocation"]
             and bundle["commands"] == prior["commands"] and bundle["worker"] == data["worker"],
             "unqualified previous " + role + " compiler input")
        for pin in (*data["native_inputs"], data["worker"], *data["sources"]):
            need(reference(pin["path"]) == pin, "changed " + role + " input " + pin["path"])
        for pin in (*data["sources"], plan["producer_member"]):
            source = Path(pin["path"])
            need(source.read_bytes() == git(REPO, "show", f"{NATIVE_REVISION}:{source.relative_to(REPO)}"),
                 "unpublished native source bytes " + str(source))
        need(data["entry"] in data["sources"] and len(data["commands"]) == 2
             and all(ROLE_CFG[role] in args and data["entry"]["path"] in args for args in data["commands"]),
             "different effective " + role + " compiler arguments")
    return plan


def require_published_operator():
    revision = git(WORKSPACE, "rev-parse", "HEAD").decode().strip()
    git(WORKSPACE, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    relative = Path(__file__).resolve().relative_to(WORKSPACE)
    need(Path(__file__).read_bytes() == git(WORKSPACE, "show", f"{revision}:{relative}"),
         "unstaged epoch 166 operator source")
    return revision


def repriced_plan(plan):
    revision = require_published_operator()
    state = Path(plan["root"])
    old_build = Path(plan["roles"]["owner"]["output"]).parent
    new_build = old_build.with_name(old_build.name + REPRICE_SUFFIX)
    old_guard = Path(plan["guard_runtime"])
    new_guard = old_guard.with_name(old_guard.name.removesuffix("-v1") + REPRICE_SUFFIX)
    evidence = dict(path=str(state / "PHYSICAL_CAP_REPRICE_PREVIEW.json"), sha256=REPRICE_SHA)
    preview = read(evidence)
    before = read(preview["previous_guard"])
    sample = read(preview["peak_sample"])
    terminal = read(preview["terminal"])
    fit = read(preview["private_enrollment"])
    peak = preview["peak_sample_bytes"]
    need(preview["schema"] == "horizon-epoch166-physical-cap-reprice-preview-v1"
         and preview["proposed_worker_cap_bytes"] == REPRICED_CAP
         and before["maximum_root_physical_bytes"] == 288 << 30
         and sample["plan_sha256"] == preview["previous_guard"]["sha256"]
         and sample["producer_invocation_id"] == before["invocation_id"] == terminal["owner"]["actor"]["invocation_id"]
         and sample["trip_reason"] is None
         and sample["root_physical_observation"]["conservative_physical_bytes"] == peak
         and REPRICED_CAP - peak == preview["margin_above_previous_peak"] >= 32 << 30
         and preview["unchanged_metadata_charge"] == 64 << 20
         and preview["current_native_profile_unchanged"]
         and not preview["replay_authorized"] and not preview["resource_credit_bytes"]
         and not fit["production_started"], "different predecessor peak or physical-cap evidence")
    roles = {}
    changed = set()
    for role, (member, digest) in PRIOR_BUILDS.items():
        prior_ref = dict(path=str(old_build / member), sha256=digest)
        prior = read(prior_ref)
        previous = guard_retry_plan(plan)["roles"]["guard"] if role == "guard" else plan["roles"][role]
        old_output = Path(previous["output"])
        output = new_build / role
        need(prior["commands"] == previous["commands"] and prior["source"] == NATIVE_REVISION
             and prior["pid1"]["UNIT"] == previous["unit"] and prior["pid1"]["MESSAGE_ID"] == SUCCESS
             and prior["pid1"]["INVOCATION_ID"] == prior["invocation"]
             and prior["product"] == reference(prior["product"]["path"]),
             "different qualified predecessor compiler for " + role)
        paths = [Path(pin["path"]).relative_to(REPO) for pin in previous["sources"]]
        pins = [reference(WORKSPACE / path) for path in paths]
        for path, old, new in zip(paths, previous["sources"], pins, strict=True):
            need(git(WORKSPACE, "show", f"{revision}:{path}") == Path(new["path"]).read_bytes(),
                 "different published compiled input " + str(path))
            if path == CURRENT_GUARD_MAIN:
                need(new["sha256"] == CURRENT_GUARD_MAIN_SHA, "different shared guard entry point")
            elif old["sha256"] != new["sha256"]:
                changed.add(path)

        def remap(token):
            return token.replace(str(old_output) + "/", str(output) + "/").replace(str(REPO) + "/", str(WORKSPACE) + "/")

        dynamic = dict(previous["required_fresh_digest_files"])
        if role == "owner":
            dynamic.update(
                HORIZON166_CAPTURE_GUARD_SHA256=str(new_guard / "GUARD_QUALIFIED.json"),
                HORIZON166_CAPTURE_LOG_SHA256=str(state / "OBSERVER_LOG_PREPARED_236G.json"),
                HORIZON166_NEXT_ADMISSION_INPUTS_SHA256=str(state / AFTER_72050466.admission_inputs))
        roles[role] = dict(
            previous, sources=pins, output=str(output),
            unit=previous["unit"][:-len("-v2.service" if role == "guard" else "-v1.service")] + REPRICE_SUFFIX + ".service",
            commands=[[remap(arg) for arg in argv] for argv in previous["commands"]],
            test_command=[remap(arg) for arg in previous["test_command"]],
            required_fresh_digest_files=dynamic,
            environment=dict(previous["environment"], TMPDIR=str(output / "tmp")),
            qualified_compiler=prior_ref)
    need(changed == REPRICED_SOURCES, "unexpected compiled source change for epoch 166 repricing")
    fixtures = {}
    for name, case in plan["guard_fixture_cases"].items():
        path = new_build / "guard-qualification" / Path(case["path"]).name
        argv = [str(new_guard / "tools/guard"), str(path), *case["argv"][2:]]
        cap = REPRICED_CAP + 1 if name == "over-cap" else REPRICED_CAP
        fixtures[name] = dict(case, path=str(path), argv=argv,
                              plan=dict(case["plan"], maximum_root_physical_bytes=cap))
    legacy = new_build / "guard-qualification/STATIC_legacy-cap.json"
    exact = fixtures["exact"]
    fixtures["legacy-cap"] = dict(
        exact, path=str(legacy), expected_exit=1, argv=[exact["argv"][0], str(legacy), *exact["argv"][2:]],
        plan=dict(exact["plan"], maximum_root_physical_bytes=288 << 30))
    return dict(plan, source=revision, roles=roles, guard_runtime=str(new_guard), guard_fixture_cases=fixtures,
                physical_cap_evidence=evidence)


def checked_restore(plan):
    return check_scoped_restore(plan, SCOPES[BOOT], END, PREVIEW)


def check_scoped_restore(plan, scope, end, preview):
    boot = scope.pricing.BOOT
    source, _, archive = scope.pricing.checked_source()
    signed = read(source)
    names = [Path(signed[key]["name"]).name for key in ("bootstrap_object", "terminal_object")]
    need(signed["signed_preview"] == preview and signed["predecessor_closed_and_verified"]
         and (signed["first_slot"], signed["last_slot"]) == (boot + 1, end)
         and all(data["canonical_snapshot_names"] == names for data in plan["roles"].values()),
         "different signed interval or snapshot pair")
    restored = reference(Path(plan["intake"]) / "BOOTSTRAP_RESTORED.json")
    accepted = read(restored)
    booking = read(accepted["booking"])
    read(accepted["custody"])
    path = Path(accepted["path"])
    info = path.lstat()
    snapshot = accepted["snapshot"]
    need(accepted["schema"] == "horizon-166-generation-bootstrap-restored-v1"
         and accepted["slot"] == boot and accepted["replay_admitted"] is False
         and path == scope.staging / names[0] and booking["target"] == str(path)
         and booking["source"] == source and booking["archive"] == archive
         and snapshot["crc32c_base64"] == archive["crc32c_hash"]
         and snapshot["md5_base64"] == archive["md5_hash"]
         and path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_uid, stat.S_IMODE(info.st_mode))
             == tuple(snapshot[key] for key in ("device", "inode", "size", "mtime_ns", "uid", "mode")),
         "different restored epoch 166 bootstrap inode")
    return source, signed, restored, names


def unit_state(unit):
    fields = "ActiveState,MainPID,ControlPID,ControlGroup,Result,Job"
    output = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", fields],
                                     text=True, timeout=25)
    return dict(line.split("=", 1) for line in output.splitlines())


def compile_role(role, plan, *, plan_ref=PLAN, child_script=__file__):
    entry = plan["roles"][role]
    unit = entry["unit"]
    output = Path(entry["output"])
    limits = plan["booked_build"]
    with LOCK.open("rb") as operation:
        fcntl.flock(operation, fcntl.LOCK_EX)
        pair, fleet = cap.parents(), cap.latest_fleet()
        whole, disk = cap.census(pair)
        cpu = cpu_headroom(whole, candidate_unit=unit)
        home, ram = cap.sys_availability()
        relinks = [name for name in cpu["native_caps"] if name.startswith(
                   ("horizon-control-archive146-relink-", "horizon-control-169-terminal-bank-native-relink-"))]
        reserved = sum(int(subprocess.check_output(["/usr/bin/systemctl", "show", name, "-p", "MemoryMax",
                                                   "--value"], text=True, timeout=15)) for name in relinks)
        margin = {
            "home": min(home, whole["available_home"]) - disk["required"] - limits["home_bytes"],
            "ram": min(ram, whole["available_ram"]) - whole["required_ram"] - reserved - limits["ram_bytes"],
            "cpu": cpu["logical_cpus"] * 1_000_000 - cpu["worst_busy_micros"]
                   - cpu["guarded_and_prepared_micros"] - cpu["candidate_micros"],
        }
        need(fleet == whole["fleet"] == cap.latest_fleet() and pair == cap.parents()
             and cpu["native_caps"] == native_limits() and not whole["resource_credit_bytes"],
             "epoch 166 native roster changed during booking")
        need(min(margin.values()) >= 0, f"epoch 166 {role} build does not fit: {margin}")
        output.mkdir(mode=0o700, parents=True)
        (output / "tmp").mkdir(mode=0o700)
        dynamic = {key: reference(path) for key, path in entry["required_fresh_digest_files"].items()}
        booking = save(output / "NATIVE_FIT.json", dict(
            fleet=fleet, provider=pair[0], writer=pair[1], unit=unit, margin=margin, role=role,
            plan=plan_ref, dynamic=dynamic, concurrent_relink_ram=reserved, compilation_only=True,
            physical_cap_evidence=plan.get("physical_cap_evidence"), compiled_revision=plan["source"]))
        properties = [
            "CPUQuota=100%", "CPUQuotaPeriodSec=100ms", "MemoryMax=2G", "MemorySwapMax=0",
            "RuntimeMaxSec=240", "TasksMax=96", "PrivateNetwork=yes", "NoNewPrivileges=yes",
            "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={output}",
        ]
        retry = ["--retry-guard"] if role == "guard" and plan.get("guard_retry") else []
        if plan.get("physical_cap_evidence"):
            retry = ["--reprice"]
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--service-type=exec", "--unit=" + unit,
                        *("--property=" + value for value in properties), "--", sys.executable, "-IB",
                        child_script, "child", role, booking["sha256"], *retry], check=True, timeout=35)
    deadline = time.monotonic() + 260
    while True:
        status = unit_state(unit)
        if status["ActiveState"] in ("inactive", "failed") and status["MainPID"] == status["ControlPID"] == "0":
            need(not status["ControlGroup"] and not (Path("/sys/fs/cgroup/system.slice") / unit).exists(),
                 "native build cgroup did not drain")
            break
        need(time.monotonic() < deadline, "native build did not exit: " + unit)
        time.sleep(2)
    completion = read(reference(output / "NATIVE_RESULT.json"))
    iid = completion["invocation"]
    raw = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        "UNIT=" + unit, "INVOCATION_ID=" + iid, "MESSAGE_ID=" + SUCCESS,
    ], text=True, timeout=25)
    event, = map(json.loads, raw.splitlines())
    need(completion["booking"] == booking and event["UNIT"] == unit and event["INVOCATION_ID"] == iid
         and completion["product"] == reference(output / entry["product"]), "different native build completion")
    return dict(completion, source=plan["source"], pid1=event, commands=entry["commands"],
                worker=entry["worker"], replay_started=False)


def compiled_sources(depfile):
    names = depfile.read_text().splitlines()[0].split(": ", 1)[1].split()
    return {str(Path(name).resolve(strict=True)) for name in names}


def guard_retry_plan(plan):
    guard = plan["roles"]["guard"]
    original = guard["output"]
    output = original + "-retry-v2"
    unit = guard["unit"].removesuffix("-v1.service") + "-v2.service"
    commands = [[arg.replace(original + "/", output + "/") for arg in command]
                for command in guard["commands"]]
    retry = dict(guard, output=output, unit=unit, commands=commands,
                 environment=dict(guard["environment"], TMPDIR=output + "/tmp"),
                 test_command=[arg.replace(original + "/", output + "/") for arg in guard["test_command"]])
    return dict(plan, roles=dict(plan["roles"], guard=retry), guard_retry=True)


def retained_gate(plan, source, signed, restored, names, tree):
    state = Path(plan["root"])
    original = plan["roles"]["guard"]
    old_output = Path(original["output"])
    original_pins = {
        old_output / "NATIVE_FIT.json": "0febdbd95c120c849f1372994b0542d3bbc70635f7bc6ff47ae63cf84c599eca",
        old_output / "guard.d": "4d0ad4cfceecb9a5322586ce7db401731b006648f748e09ca84f78c9d81c37a5",
        Path(plan["roles"]["gate"]["output"]) / "GATE_BUILD.json":
            "07a2202d1ed90135f9aa24302910ff92609ef3a9fb9a1b605c2f913ca51903cd",
        state / "SUCCESSOR_ROOT.json": "0ef934b9ccf695255cfbf55127bac7533a70e0537f4549791b89070ac1acacba",
        state / "sealed/deployment-seal-receipt.json":
            "923745b7f63fd75588b04a64c2cd1646b1591c3df4f7b2d094abac4a56ec9598",
    }
    for member, digest in original_pins.items():
        need(reference(member)["sha256"] == digest, "changed epoch 166 guard retry evidence " + str(member))
    status = unit_state(original["unit"])
    cgroup = Path("/sys/fs/cgroup/system.slice") / original["unit"]
    need(status["ActiveState"] == "failed" and status["Result"] == "exit-code"
         and status["MainPID"] == status["ControlPID"] == "0" and not status["Job"]
         and not status["ControlGroup"] and not cgroup.exists() and not (old_output / "NATIVE_RESULT.json").exists()
         and compiled_sources(old_output / "guard.d") == {pin["path"] for pin in original["sources"]},
         "original guard is live or failed outside the confirmed source-name mismatch")
    root = reference(state / "SUCCESSOR_ROOT.json")
    recorded = read(root)
    deployment = reference(state / "sealed/deployment-seal-receipt.json")
    gate = read(reference(Path(plan["roles"]["gate"]["output"]) / "GATE_BUILD.json"))
    info = tree.stat()
    need(recorded["root"] == str(tree) and (recorded["device"], recorded["inode"]) == (info.st_dev, info.st_ino)
         and recorded["input_deployment"] == deployment and not recorded["replay_started"]
         and recorded["predecessor_terminal"] == signed["producer_terminal"]
         and gate["signed_source"] == source and gate["bootstrap"] == restored and gate["source"] == NATIVE_REVISION
         and gate["pid1"]["MESSAGE_ID"] == SUCCESS and gate["pid1"]["UNIT"] == plan["roles"]["gate"]["unit"]
         and gate["product"] == reference(gate["product"]["path"])
         and (state / "canonical-hashes.txt").read_text().splitlines() == names
         and not (Path(plan["guard_runtime"]) / "GUARD_QUALIFIED.json").exists()
         and not (state / "ADMISSION_INPUTS.json").exists(),
         "different gate, sealed root, or already staged successor")
    return root, deployment


def child(role, digest, retry_guard, reprice):
    plan = read(PLAN)
    need(not retry_guard or role == "guard", "only the exact failed guard build may use the retry output")
    if reprice:
        plan = repriced_plan(plan)
    elif retry_guard:
        plan = guard_retry_plan(plan)
    run_booked_child(role, digest, plan, PLAN)


def run_booked_child(role, digest, plan, plan_ref):
    entry = plan["roles"][role]
    output = Path(entry["output"])
    booking = {"path": str(output / "NATIVE_FIT.json"), "sha256": digest}
    proof = read(booking)
    unit = entry["unit"]
    group = Path("/sys/fs/cgroup/system.slice") / unit
    iid = os.environ["INVOCATION_ID"]
    need(proof["plan"] == plan_ref and proof["role"] == role and proof["unit"] == unit
         and proof["compiled_revision"] == plan["source"]
         and proof["physical_cap_evidence"] == plan.get("physical_cap_evidence")
         and proof["compilation_only"] and min(proof["margin"].values()) >= 0
         and Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{unit}"
         and (group / "memory.max").read_text().strip() == str(2 << 30)
         and (group / "memory.swap.max").read_text().strip() == "0"
         and (group / "cpu.max").read_text().split() == ["100000", "100000"]
         and (group / "pids.max").read_text().strip() == "96",
         "different epoch 166 compiler booking or cgroup")
    dynamic = proof["dynamic"]
    need(dynamic == {key: reference(path) for key, path in entry["required_fresh_digest_files"].items()},
         "changed fresh native input")
    for pin in (*entry["native_inputs"], *entry["sources"]):
        need(reference(pin["path"]) == pin, "changed booked native input")
    env = dict(entry["environment"], **{key: pin["sha256"] for key, pin in dynamic.items()})
    for command in entry["commands"]:
        subprocess.run(command, cwd=output, env=env, check=True, timeout=120)
    need(compiled_sources(output / f"{role}.d") == {pin["path"] for pin in entry["sources"]},
         "compiled source scope differs")
    tests = subprocess.check_output(entry["test_command"], cwd=output, env=env, text=True, timeout=45)
    need(f"{entry['expected_passes']} passed; 0 failed" in tests, "epoch 166 focused native tests failed")
    save(output / "NATIVE_RESULT.json", dict(
        invocation=iid, booking=booking, tests=tests, product=reference(output / entry["product"])))


def stage_root(plan, signed, source, restored, names, gate, *, tree=None):
    state = Path(plan["root"])
    guard_state = Path(plan["guard_runtime"])
    if tree is None:
        tree = PRIVATE / "epoch166-independent-cold-20261120-v1/bounded-from-72050466-20261203-v1"
    state.mkdir(mode=0o755)
    guard_state.mkdir(mode=0o700)
    (state / "barrier").mkdir(mode=0o755)
    (state / "guard-receipts").mkdir(mode=0o700)
    tree.mkdir(mode=0o755)
    for directory in (state, state / "barrier", tree):
        directory.chmod(0o755)
    for suffix in ("ledger", "private", "private/state", "tmp", "scratch", "scratch/.historical-runtime"):
        path = tree / suffix
        path.mkdir(mode=0o700)
        os.chown(path, 1001, 1003)
    compact_indexes = tree / "ledger/compact-indexes"
    compact_indexes.mkdir(mode=0o755)
    compact_indexes.chmod(0o755)
    manifest = state / "canonical-hashes.txt"
    with manifest.open("xb") as stream:
        stream.write(("\n".join(names) + "\n").encode())
        stream.flush()
        os.fsync(stream.fileno())
    manifest.chmod(0o444)
    gate_ref = save(Path(plan["roles"]["gate"]["output"]) / "GATE_BUILD.json",
                    dict(gate, signed_source=source, bootstrap=restored))
    deployment = seal(state / "sealed", {
        plan["producer"]: (Path(plan["producer_member"]["path"]), 0o444),
        "gate": (Path(gate["product"]["path"]), 0o555),
        "historical-worker-v1-5-6": (Path(gate["worker"]["path"]), 0o555),
        "canonical-hashes.txt": (manifest, 0o444),
        "SIGNED_SOURCE_PAIR.json": (Path(source["path"]), 0o444),
        "GATE_BUILD.json": (Path(gate_ref["path"]), 0o444),
    }, state / "inputs-plan.json")
    info = tree.stat()
    root = save(state / "SUCCESSOR_ROOT.json", dict(
        schema="horizon-166-successor-root-v1", root=str(tree), device=info.st_dev, inode=info.st_ino,
        predecessor_terminal=signed["producer_terminal"], input_deployment=deployment, replay_started=False))
    return root, deployment, tree


def qualify_guard(plan, root, deployment, *, build_role=compile_role):
    state = Path(plan["guard_runtime"])
    build = build_role("guard", plan)
    build_ref = save(Path(plan["roles"]["guard"]["output"]) / "GUARD_BUILD.json",
                     dict(build, dispatch=build["booking"], inputs=deployment, root=root))
    tools = seal(state / "tools", {
        "guard": (Path(build["product"]["path"]), 0o555),
        "GUARD_BUILD.json": (Path(build_ref["path"]), 0o444),
    }, state / "tools-plan.json")
    guard = reference(state / "tools/guard")
    need(guard["sha256"] == build["product"]["sha256"], "different guard seal")
    cases = {}
    Path(plan["guard_fixture_cases"]["exact"]["path"]).parent.mkdir(mode=0o700)
    from closed_successor import persist

    for name, case in plan["guard_fixture_cases"].items():
        path = Path(case["path"])
        persist(path, (json.dumps(case["plan"], indent=2) + "\n").encode())
        pin = reference(path)
        argv = [token.replace("{plan_sha256}", pin["sha256"]).replace("{guard_sha256}", guard["sha256"])
                for token in case["argv"]]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=25)
        need(result.returncode == case["expected_exit"],
             f"guard fixture {name} exit {result.returncode}: {result.stderr}")
        if name == "exact":
            witness = json.loads(result.stdout)
            need(witness["unit"] == plan["producer"] and witness["plan_sha256"] == pin["sha256"]
                 and witness["self_sha256"] == guard["sha256"] and witness["validated"] is True
                 and witness["resource_samples_taken"] == 0
                 and all(witness[key] is False for key in ("replay_launch_authorized", "protective_guard_proven",
                                                           "producer_signaled", "remote_mutations", "r2_mutations")),
                 "guard fixture omitted the inert native witness")
        else:
            refusal = ("unknown recovery guard unit" if name == "prior-unit"
                       else "physical cap, floor, receipt path or DATA proof differs")
            need(refusal in result.stderr and not result.stdout, "wrong guard refusal for " + name)
            witness = dict(refused=True, status=result.returncode, stderr=result.stderr)
        cases[name] = dict(plan=pin, result=witness)
    return save(state / "GUARD_QUALIFIED.json", dict(
        schema="horizon-166-successor-guard-qualification-v1", build=build_ref, guard=guard, tools=tools,
        inputs=deployment, root=root, cases=cases, production_started=False,
        physical_cap_evidence=plan.get("physical_cap_evidence")))


def prepare_owner(plan, source, restored, root, deployment, tree, guard, *,
                  scope=SCOPES[BOOT], build_role=compile_role):
    state = Path(plan["root"])
    unit = plan["producer"]
    ns = preflight(state=state, guard_path=Path(guard["path"]), completed=Path(restored["path"]),
                   staging=scope.staging, source_reader=scope.pricing.checked_source, unit_name=unit)
    namespace = read(ns)
    need(namespace["root"] == root and namespace["guard"] == guard and namespace["source"] == source
         and namespace["bootstrap"] == restored and not namespace["replay_started"]
         and Path(namespace["unit"]["path"]).name == unit, "different native namespace qualification")
    log_path = tree / "producer.log"
    reprice = plan.get("physical_cap_evidence")
    log_name = "OBSERVER_LOG_PREPARED.json"
    admission_name = "ADMISSION_INPUTS.json"
    tools_name = "owner-tools-v1"
    plan_name = "owner-tools-plan.json"
    if reprice:
        old = read(dict(path=str(state / log_name),
                        sha256="8b7669a0b0ab37dc95796a2050a14eda5bbe8ad9f09d16155d1bc9437f2b6368"))
        info = log_path.lstat()
        need(old["path"] == str(log_path) and old["successor_root"] == root
             and (info.st_dev, info.st_ino, info.st_size) == (old["device"], old["inode"], 0)
             and stat.S_ISREG(info.st_mode) and (info.st_uid, info.st_gid, info.st_nlink) == (0, 0, 1)
             and stat.S_IMODE(info.st_mode) == 0o600 and old["initial_size"] == 0,
             "retained producer append inode changed")
        log_name = "OBSERVER_LOG_PREPARED_236G.json"
        admission_name = AFTER_72050466.admission_inputs
        tools_name = AFTER_72050466.owner_tools
        plan_name = "owner-tools-236g-plan.json"
    else:
        with log_path.open("xb") as stream:
            os.fsync(stream.fileno())
        info = log_path.stat()
    log = save(state / log_name, dict(
        schema="horizon-166-observer-log-prepared-v1", path=str(log_path), device=info.st_dev,
        inode=info.st_ino, initial_size=info.st_size, guard_qualification=guard, successor_root=root))
    admission = save(state / admission_name, dict(
        schema="horizon-166-successor-admission-inputs-v1", root=root, inputs=deployment, guard=guard,
        namespace=ns, bootstrap=restored, append_log=log, unit=namespace["unit"], replay_launch_authorized=False,
        physical_cap_evidence=reprice))
    owner = build_role("owner", plan)
    build = save(Path(plan["roles"]["owner"]["output"]) / "OWNER_BUILD.json", dict(
        owner, schema="horizon-166-successor-owner-build-v1", revision=plan["source"], inputs=admission,
        config=owner["booking"], launched=False, sources=plan["roles"]["owner"]["sources"]))
    destination = seal(state / tools_name, {
        "horizon-epoch166-reproduction-admission": (Path(owner["product"]["path"]), 0o555),
        "OWNER_BUILD.json": (Path(build["path"]), 0o444),
    }, state / plan_name)
    if reprice:
        binary = state / tools_name / "horizon-epoch166-reproduction-admission"
        actual = json.loads(subprocess.check_output([binary, "scope"], text=True, timeout=20))
        need(actual["successor_admission_inputs"] == admission and actual["guard_qualification"] == guard
             and actual["append_log"] == log, "different native scope after repricing")
    return dict(owner=build, deployment=destination, guard=guard, namespace=ns, admission=admission)


def stage_repriced(original, check_only):
    plan = repriced_plan(original)
    state = Path(plan["root"])
    source, signed, restored, _ = checked_restore(plan)
    old_admission = read(dict(path=str(state / "ADMISSION_INPUTS.json"),
                              sha256="007f17a5dacbee0863bb9b4cbe378c5562274b0db13e166a00c93bc79d1dac8b"))
    root = old_admission["root"]
    tree = Path(read(root)["root"])
    deployment = old_admission["inputs"]
    root_data = read(root)
    info = tree.lstat()
    need(old_admission["bootstrap"] == restored and old_admission["replay_launch_authorized"] is False
         and root_data["predecessor_terminal"] == signed["producer_terminal"]
         and root_data["predecessor_terminal"] == read(plan["physical_cap_evidence"])["terminal"]
         and root_data["input_deployment"] == deployment
         and (root_data["device"], root_data["inode"]) == (info.st_dev, info.st_ino)
         and tree == PRIVATE / "epoch166-independent-cold-20261120-v1/bounded-from-72050466-20261203-v1"
         and read(deployment)["destination"] == str(state / "sealed") and not root_data["replay_started"],
         "different retained epoch 166 stage or predecessor")
    for name in (UNIT, plan["guard_service"], plan["guard_timer"]):
        row = unit_state(name)
        need(row["ActiveState"] == "inactive" and not row["Job"] and not row.get("ControlGroup")
             and row.get("MainPID", "0") in ("", "0") and row.get("ControlPID", "0") in ("", "0"),
             "epoch 166 successor unit is occupied: " + name)
    need(not any((state / name).exists() for name in (
        "START_INTENT.json", "barrier/allow", "ACTUAL_GUARD_PLAN.json", "FIRST_GUARD.json",
        "ACTUAL_ADMISSION_AND_PROTECTION.json", "FIRST_PROTECTED_WORKER.json",
        AFTER_72050466.admission_inputs, AFTER_72050466.owner_tools)),
        "epoch 166 replay or repriced stage already has an owner")
    result = dict(root=root, deployment=deployment, source=plan["source"], predecessor=signed["producer_terminal"],
                  physical_cap_evidence=plan["physical_cap_evidence"], replay_started=False)
    if check_only:
        return result
    Path(plan["guard_runtime"]).mkdir(mode=0o700)
    guard = qualify_guard(plan, root, deployment)
    result["inputs"] = result.pop("deployment")
    result.update(prepare_owner(plan, source, restored, root, deployment, tree, guard))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("stage")
    sub.add_parser("check-guard-retry")
    sub.add_parser("retry-guard")
    sub.add_parser("check-repriced")
    sub.add_parser("stage-repriced")
    native = sub.add_parser("child")
    native.add_argument("role", choices=ROLE_CFG)
    native.add_argument("booking_digest")
    variants = native.add_mutually_exclusive_group()
    variants.add_argument("--retry-guard", action="store_true")
    variants.add_argument("--reprice", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 campaign identity")
    os.umask(0o077)
    if args.action == "child":
        child(args.role, args.booking_digest, args.retry_guard, args.reprice)
        return
    plan = checked_plan()
    if args.action in ("check-repriced", "stage-repriced"):
        result = stage_repriced(plan, args.action == "check-repriced")
    elif args.action == "check":
        result = dict(source=NATIVE_REVISION, plan=PLAN, producer=UNIT, roles=list(plan["roles"]),
                      guard_cases=list(plan["guard_fixture_cases"]), staged=False)
    else:
        revision = None if args.action == "check-guard-retry" else require_published_operator()
        source, signed, restored, names = checked_restore(plan)
        for unit in (UNIT, plan["guard_service"], plan["guard_timer"]):
            status = unit_state(unit)
            need(status["ActiveState"] == "inactive" and status.get("MainPID", "0") in ("", "0")
                 and status.get("ControlPID", "0") in ("", "0") and not status["Job"]
                 and not status.get("ControlGroup"),
                 "epoch 166 successor unit is occupied: " + unit)
        tree = PRIVATE / "epoch166-independent-cold-20261120-v1/bounded-from-72050466-20261203-v1"
        if args.action in ("check-guard-retry", "retry-guard"):
            root, deployment = retained_gate(plan, source, signed, restored, names, tree)
            plan = guard_retry_plan(plan)
        else:
            base = Path(plan["roles"]["gate"]["output"]).parent
            need(not any(path.exists() for path in (base, Path(plan["root"]), Path(plan["guard_runtime"]), tree)),
                 "epoch 166 staging output already exists")
            gate = compile_role("gate", plan)
            need(checked_restore(plan) == (source, signed, restored, names), "bootstrap changed during gate build")
            root, deployment, tree = stage_root(plan, signed, source, restored, names, gate)
        if args.action == "check-guard-retry":
            result = dict(root=root, deployment=deployment, guard_output=plan["roles"]["guard"]["output"],
                          replay_started=False)
        else:
            guard = qualify_guard(plan, root, deployment)
            result = dict(prepare_owner(plan, source, restored, root, deployment, tree, guard),
                          operator_revision=revision, replay_started=False)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
