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
SCRIPTS = REPO / "scripts/horizon_epoch166_bounded_reproduction"
sys.path[:0] = [str(SCRIPTS), str(REPO / "scripts/horizon_epoch170_checkpoint_suffix")]

import capture_enrollment as cap
from following_prepare import git, need, read, reference, save, seal
from mixed_assembly170_enrollment import cpu_headroom, native_limits
from next166_bootstrap import SCOPES
from next166_preflight import preflight
from next_checkpoint166_72050466_inputs import BOOT, END, PREVIEW, UNIT, checked_source

PLAN = {
    "path": str(PRIVATE / "anza-epoch166-72057246-native-plan-published-v1/NATIVE_PLAN.json"),
    "sha256": "998ffd48faeb167673b03d8caaf6ca1b91a1a9304055eccaf5cf5a290b3e4d91",
}
NATIVE_REVISION = "f924324efdcac55cbd1f9989d1ef51a5e77ccbcc"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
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


def checked_restore(plan):
    source, _, archive = checked_source()
    signed = read(source)
    names = [Path(signed[key]["name"]).name for key in ("bootstrap_object", "terminal_object")]
    need(signed["signed_preview"] == PREVIEW and signed["predecessor_closed_and_verified"]
         and (signed["first_slot"], signed["last_slot"]) == (BOOT + 1, END)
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
         and accepted["slot"] == BOOT and accepted["replay_admitted"] is False
         and path == SCOPES[BOOT].staging / names[0] and booking["target"] == str(path)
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


def compile_role(role, plan):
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
            plan=PLAN, dynamic=dynamic, concurrent_relink_ram=reserved, compilation_only=True))
        properties = [
            "CPUQuota=100%", "CPUQuotaPeriodSec=100ms", "MemoryMax=2G", "MemorySwapMax=0",
            "RuntimeMaxSec=240", "TasksMax=96", "PrivateNetwork=yes", "NoNewPrivileges=yes",
            "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={output}",
        ]
        retry = ["--retry-guard"] if role == "guard" and plan.get("guard_retry") else []
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--service-type=exec", "--unit=" + unit,
                        *("--property=" + value for value in properties), "--", sys.executable, "-IB",
                        __file__, "child", role, booking["sha256"], *retry], check=True, timeout=35)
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
    return dict(completion, source=NATIVE_REVISION, pid1=event, commands=entry["commands"],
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


def child(role, digest, retry_guard):
    plan = read(PLAN)
    need(not retry_guard or role == "guard", "only the exact failed guard build may use the retry output")
    entry = (guard_retry_plan(plan) if retry_guard else plan)["roles"][role]
    output = Path(entry["output"])
    booking = {"path": str(output / "NATIVE_FIT.json"), "sha256": digest}
    proof = read(booking)
    unit = entry["unit"]
    group = Path("/sys/fs/cgroup/system.slice") / unit
    iid = os.environ["INVOCATION_ID"]
    need(proof["plan"] == PLAN and proof["role"] == role and proof["unit"] == unit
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


def stage_root(plan, signed, source, restored, names, gate):
    state = Path(plan["root"])
    guard_state = Path(plan["guard_runtime"])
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
        UNIT: (Path(plan["producer_member"]["path"]), 0o444),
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


def qualify_guard(plan, root, deployment):
    state = Path(plan["guard_runtime"])
    build = compile_role("guard", plan)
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
            need(witness["unit"] == UNIT and witness["plan_sha256"] == pin["sha256"]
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
        inputs=deployment, root=root, cases=cases, production_started=False))


def prepare_owner(plan, source, restored, root, deployment, tree, guard):
    state = Path(plan["root"])
    scope = SCOPES[BOOT]
    ns = preflight(state=state, guard_path=Path(guard["path"]), completed=Path(restored["path"]),
                   staging=scope.staging, source_reader=scope.pricing.checked_source, unit_name=UNIT)
    namespace = read(ns)
    need(namespace["root"] == root and namespace["guard"] == guard and namespace["source"] == source
         and namespace["bootstrap"] == restored and not namespace["replay_started"]
         and Path(namespace["unit"]["path"]).name == UNIT, "different native namespace qualification")
    log_path = tree / "producer.log"
    with log_path.open("xb") as stream:
        os.fsync(stream.fileno())
    info = log_path.stat()
    log = save(state / "OBSERVER_LOG_PREPARED.json", dict(
        schema="horizon-166-observer-log-prepared-v1", path=str(log_path), device=info.st_dev,
        inode=info.st_ino, initial_size=info.st_size, guard_qualification=guard, successor_root=root))
    admission = save(state / "ADMISSION_INPUTS.json", dict(
        schema="horizon-166-successor-admission-inputs-v1", root=root, inputs=deployment, guard=guard,
        namespace=ns, bootstrap=restored, append_log=log, unit=namespace["unit"], replay_launch_authorized=False))
    owner = compile_role("owner", plan)
    build = save(Path(plan["roles"]["owner"]["output"]) / "OWNER_BUILD.json", dict(
        owner, schema="horizon-166-successor-owner-build-v1", revision=NATIVE_REVISION, inputs=admission,
        config=owner["booking"], launched=False, sources=plan["roles"]["owner"]["sources"]))
    destination = seal(state / "owner-tools-v1", {
        "horizon-epoch166-reproduction-admission": (Path(owner["product"]["path"]), 0o555),
        "OWNER_BUILD.json": (Path(build["path"]), 0o444),
    }, state / "owner-tools-plan.json")
    return dict(owner=build, deployment=destination, guard=guard, namespace=ns, admission=admission)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("stage")
    sub.add_parser("check-guard-retry")
    sub.add_parser("retry-guard")
    native = sub.add_parser("child")
    native.add_argument("role", choices=ROLE_CFG)
    native.add_argument("booking_digest")
    native.add_argument("--retry-guard", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 campaign identity")
    os.umask(0o077)
    if args.action == "child":
        child(args.role, args.booking_digest, args.retry_guard)
        return
    plan = checked_plan()
    if args.action == "check":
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
