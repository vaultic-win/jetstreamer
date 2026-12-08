"""Dispatch the exact epoch 212 checkpoint segment to private anchored PoH verification."""

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
RUNTIME = BASE / "horizon212-hourly-91635541-runtime-v2"
PLAN = {
    "path": str(BASE / "horizon212-91635541-post-exit-verification-preparation-v1/verify-segment-plan.json"),
    "sha256": "ba744e42aa41232f5b2c9d5b043ecfd7bd2ada115ec42b2eaeaa7a5ef975668d",
}
STATE = BASE / "horizon212-91635541-private-verification-v1"
TERMINAL = RUNTIME / "terminal.json"
PRODUCER = "horizon-qualify-212-hourly-91635541-v2.service"
WATCHER = "epoch212-hourly-91635541-terminal-v2.service"
GUARD = "horizon-212-hourly-91635541-protective-v2.service"
GUARD_TIMER = GUARD.removesuffix(".service") + ".timer"
DISPATCH = "qa-foundation-212-91635541-verification-dispatch-v1.service"
UNIT = "qa-foundation-212-91635541-private-verification-v1.service"
CONTROL = BASE / "horizon-seven-publication-controller-v222"
CADENCE = "foundation-publication-cadence-v222.service"
CADENCE_TIMER = CADENCE.removesuffix(".service") + ".timer"
BASE_RELEASE = {
    "path": str(BASE / "horizon296-v4-native-roster-release-v2/acceptance.json"),
    "sha256": "76668ed4249bcb15259bac1805c6a120be983dfd3a4b85a2c8757d91be018aa7",
}
TOOLS = BASE / "horizon296-v4-private-verification-tools-v3"
SOURCE_PATH = "scripts/horizon_foundation_delivery247_20261124/epoch212_91635541_verify.py"
CHECKOUT = "/home/ubuntu/workspace/jetstreamer"
ACTOR = Path(__file__).resolve()
CPUS = {40, 41, 42, 43}
DISPATCH_CPU = "45"
MEMORY = 8 << 30
EVIDENCE = 64 << 20
TIMEOUT = 900
EMPTY = {"ActiveState": "inactive", "MainPID": "0", "ControlPID": "0", "ControlGroup": "", "Job": ""}
OWNER = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
CADENCE_FIELDS = "ActiveState,Job,InvocationID,Result,ExecStart"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"

TOKEN_CONTROLLER = "qa-229-hourly-98977565-token-trial-controller-v1.service"
TOKEN_CONTROLLER_LAUNCH = BASE / "horizon229-98977565-token-trial-fleet-v1/controller-launch.json"
CHECKPOINT_SUPPORT = {
    "checkpoint-foundation-227-98241655-private-verification.service":
        ("horizon227-98241655-private-verification-v1", "dispatch", 0),
    "qa-foundation-227-98241655-private-verification-v1.service":
        ("horizon227-98241655-private-verification-v1", "launch", 64 << 20),
    "qa-foundation-227-98241655-overlap-dispatch-v1.service":
        ("horizon227-checkpoint-98241655-retained-production-v1/strict-overlap-run-v1", "dispatch", 0),
    "qa-foundation-227-98241655-strict-overlap-v1.service":
        ("horizon227-checkpoint-98241655-retained-production-v1/strict-overlap-run-v1", "launch", 64 << 20),
    "qa-foundation-230-99633916-overlap-dispatch-v1.service":
        ("horizon230-99633916-private-overlap-v1", "dispatch", 0),
    "qa-foundation-266-115114663-verification-dispatch-v1.service":
        ("horizon266-through-115114663-full-poh-v1", "dispatch", 0),
    "foundation-266-through-115114663-full-poh-v1.service":
        ("horizon266-through-115114663-full-poh-v1", "launch", 64 << 20),
}


class RetryFit(Exception):
    """An unrelated live lifecycle can clear the fit gate on a later observation."""


def run(*argv, timeout=60):
    return subprocess.check_output(argv, text=True, timeout=timeout).strip()


def props(unit, fields):
    return dict(line.split("=", 1) for line in run("systemctl", "show", unit, "-p", fields).splitlines())


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def reference(path, sealed=True):
    path = Path(path)
    info = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(info.st_mode), path
    if sealed:
        assert info.st_uid == 0 and not info.st_mode & 0o222, path
    return {"path": str(path), "sha256": sha(path)}


def bound(ref, sealed=True):
    path = Path(ref["path"])
    assert path.stat().st_size <= 16 << 20, path
    assert reference(path, sealed) == ref, path
    return json.loads(path.read_bytes())


def publish(path, body):
    payload = (json.dumps(body, sort_keys=True, indent=2) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent) as out:
        os.fchmod(out.fileno(), 0o400)
        out.write(payload)
        out.flush()
        os.fsync(out.fileno())
        try:
            os.link(out.name, path)
        except FileExistsError:
            assert path.read_bytes() == payload, path
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path)


def ready_plan():
    plan = bound(PLAN)
    assert plan["epoch"] == 212 and plan["publication_authorized"] is False
    assert plan["verification_admitted"] is False
    for key in ("producer_registration", "watcher", "prior_full_poh", "prior_order_witness", "prior_anchor", "source"):
        bound(plan[key])
    assert plan["prior_archive"]["identity"] == ident(Path(plan["prior_archive"]["path"]).stat())
    return plan


def ident(info):
    return dict(device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                ctime_ns=info.st_ctime_ns, mtime_ns=info.st_mtime_ns)


def check_terminal(plan, terminal):
    assert terminal["schema"] == "foundation-epoch212-hourly-terminal-v1" and terminal["epoch"] == 212
    assert terminal["unit"] == plan["unit"] == PRODUCER
    assert terminal["invocation_id"] == plan["producer_invocation_id"]
    assert terminal["launch"] == plan["producer_registration"]
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None, terminal.get("failure")
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["publication_authorized"] is False
    captured = terminal["producer"]
    assert captured["Id"] == PRODUCER and captured["InvocationID"] == terminal["invocation_id"]
    assert captured["Result"] == "success" and captured["ExecMainStatus"] == "0"
    expected = plan["expected"]
    assert (terminal["first_recorded_slot"], terminal["last_slot"], terminal["recorded_positions"]) == (
        expected["first_slot"], expected["last_slot"], expected["positions"])
    output = terminal["private_output"]
    assert output["native_manifest_complete_verified"] is True
    checkpoint = output["terminal_checkpoint"]
    assert checkpoint["slot"] == expected["last_slot"] and checkpoint["slot_complete"] is True
    assert checkpoint["accounts_hash"] == expected["terminal_accounts_hash"]
    assert checkpoint["last_blockhash"] == expected["terminal_blockhash"]
    for key in ("archive", "manifest"):
        artifact = output[key]
        assert artifact["path"] == plan["pending_terminal"][key]
        assert re.fullmatch("[0-9a-f]{64}", artifact["sha256"])


def clean_success(unit, invocation, boot):
    event = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                           f"UNIT={unit}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS}"))
    assert (event["UNIT"], event["INVOCATION_ID"], event["_BOOT_ID"]) == (unit, invocation, boot)
    return event["__CURSOR"]


def drained(unit, manager=EMPTY):
    assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), unit
    assert props(unit, ",".join(manager)) == manager, unit


def closed_inputs(plan):
    terminal_ref = reference(TERMINAL)
    terminal = bound(terminal_ref)
    check_terminal(plan, terminal)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    exit_proof = bound(terminal["pid1_exit"])
    assert exit_proof["boot_id"] == terminal["boot_id"] == boot
    assert exit_proof["launch"] == terminal["launch"] and exit_proof["properties"] == terminal["producer"]
    assert exit_proof["producer_invocation"] == terminal["invocation_id"]
    assert exit_proof["producer_pid"] == terminal["producer_pid"]
    for unit in (PRODUCER, WATCHER):
        drained(unit)
    journal = {
        PRODUCER: clean_success(PRODUCER, terminal["invocation_id"], boot),
        WATCHER: clean_success(WATCHER, bound(plan["watcher"])["watcher"]["InvocationID"], boot),
    }
    timer = {"ActiveState": "inactive", "Job": "", "InvocationID": ""}
    assert terminal["timer"]["Id"] == GUARD_TIMER
    assert props(GUARD_TIMER, ",".join(timer)) == {key: terminal["timer"][key] for key in timer} == timer
    guard = terminal["guard"]
    assert guard["Id"] == GUARD and guard["ActiveState"] in ("inactive", "failed")
    keys = EMPTY.keys() | {"InvocationID", "Result", "ExecMainStatus"}
    assert all(guard[key] == EMPTY[key] for key in EMPTY if key != "ActiveState")
    drained(GUARD, {key: guard[key] for key in keys})
    if guard["ActiveState"] == "failed":
        assert (guard["Result"], guard["ExecMainStatus"]) == ("exit-code", "1")
        event = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json",
                               f"_SYSTEMD_UNIT={GUARD}", f"_SYSTEMD_INVOCATION_ID={guard['InvocationID']}",
                               "--grep=^guarded producer disappeared without a stop intent$"))
        producer_exit = int(terminal["producer"]["ExecMainExitTimestampMonotonic"])
        assert event["_BOOT_ID"] == boot
        assert 0 < producer_exit < int(guard["ExecMainStartTimestampMonotonic"]) <= int(
            event["__MONOTONIC_TIMESTAMP"]) <= int(guard["ExecMainExitTimestampMonotonic"])

    output = terminal["private_output"]
    for key in ("archive", "manifest"):
        artifact = output[key]
        path = Path(artifact["path"])
        info = path.lstat()
        assert path.resolve() == path and stat.S_ISREG(info.st_mode)
        assert info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o600
        assert ident(info) == artifact["identity"]
    archive = Path(output["archive"]["path"])
    assert not archive.with_suffix(".jet.sha256").exists()
    manifest_ref = {key: output["manifest"][key] for key in ("path", "sha256")}
    manifest = bound(manifest_ref, sealed=False)
    expected = plan["expected"]
    assert manifest["epoch"] == 212 and manifest["archive_sha256"] == output["archive"]["sha256"]
    assert manifest["output_slot_start"] == expected["first_slot"]
    assert manifest["output_slot_count"] == expected["positions"]
    assert manifest["terminal"] == output["terminal_checkpoint"]
    assert reference(TERMINAL) == terminal_ref
    return {"terminal": terminal_ref, "archive": output["archive"], "manifest": manifest_ref, "pid1_success": journal}


def git(*args):
    return subprocess.check_output(("/usr/bin/git", "-c", f"safe.directory={CHECKOUT}", "-C", CHECKOUT, *args),
                                   timeout=30)


def qualify_reader(plan, require_install=False):
    proof = bound(plan["qualified_reader"])
    build = bound(proof["build"])
    assert proof["compiled_paths"] == build["compiled_sources"]
    assert proof["reader"] == build["artifacts"]["verify_archive"] == reference(plan["argv"][0])
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    for path, expected in proof["compiled_paths"].items():
        assert hashlib.sha256(git("show", f"{tip}:{path}")).hexdigest() == expected, path
    git("diff", "--exit-code", build["revision"], tip, "--", *proof["resolution_scope"])
    if require_install:
        assert hashlib.sha256(git("show", f"{tip}:{SOURCE_PATH}")).hexdigest() == sha(ACTOR)
    return {"tip": tip, "reader": proof["reader"], "compiled_paths": len(proof["compiled_paths"])}


def live_release(manager):
    matches = []
    for path in BASE.glob("horizon*/installation.json"):
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o222 or info.st_size > 1 << 20:
            continue
        install_ref = reference(path)
        install = bound(install_ref)
        binding = install.get("standing_binding")
        if binding and binding["path"] + " run ;" in manager["ExecStart"]:
            matches.append((install_ref, install))
    if len(matches) != 1:
        raise RetryFit("standing cadence needs one accepted native roster installation")
    install_ref, install = matches[0]
    assert install["same_timer_and_hooks"] is True
    assert install["admission_authorized"] is install["publication_authorized"] is False
    release_ref = install["acceptance"]
    release = bound(release_ref)
    assert release["cadence_entry"] == install["standing_binding"] == reference(release["cadence_entry"]["path"])
    child_ref, child = release_ref, release
    seen = set()
    while True:
        assert child_ref["path"] not in seen, "roster successor chain cycles"
        seen.add(child_ref["path"])
        assert child["admission_authorized"] is child["publication_authorized"] is False
        proof = bound(child["qualification"])
        assert proof["same_cutoff_equivalent"] is True and proof["roster"] == child["roster"]
        assert proof["admission_issued"] is proof["publication_authorized"] is False
        if child_ref == BASE_RELEASE:
            break
        prev = child.get("previous_release")
        if prev is None:
            raise RetryFit("standing roster has no qualified successor chain from the sealed baseline")
        previous = bound(prev)
        assert proof["previous_release"] == prev
        assert child["previous_roster"] == previous["roster"] and child["previous_binding"] == previous["cadence_entry"]
        child_ref, child = prev, previous
    assert reference(release["roster"]["path"]) == release["roster"]
    return install_ref, release_ref, release


def support_tools():
    for name, expected in (
        ("prepare_v4_on_drain.py", "b70d61c4818f0e373520e06339ac0e86726704f56b2564b3e3ec9bb9c5f240fa"),
        ("launch_v4_assembly.py", "f7e712f0bd456373451a757105bad58503dbdf5020dadb78c4f096b24abf7d29"),
    ):
        assert reference(TOOLS / name)["sha256"] == expected
    assert not (TOOLS / "__pycache__").exists()
    sys.path.insert(0, str(TOOLS))
    try:
        return runpy.run_path(str(TOOLS / "launch_v4_assembly.py"))
    finally:
        sys.path.pop(0)


def time_to_cadence():
    timer = props(CADENCE_TIMER, "ActiveState,InvocationID,Unit")
    assert timer["ActiveState"] == "active" and timer["Unit"] == CADENCE
    next_usec = run("busctl", "get-property", "org.freedesktop.systemd1",
                   "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dca"
                   "dence_2dv222_2etimer", "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    assert next_usec.startswith("t ")
    return int(next_usec.split()[1]) / 1_000_000 - time.monotonic()


def verify_owner(unit, cpuset, ram):
    iid = os.environ["INVOCATION_ID"]
    owner = props(unit, OWNER)
    assert owner == dict(Id=unit, ActiveState="active", InvocationID=iid, MainPID=str(os.getpid()),
                         ControlGroup=f"/system.slice/{unit}", AllowedCPUs=cpuset,
                         MemoryMax=str(ram), MemorySwapMax="0")
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::{owner['ControlGroup']}"
    return owner


@contextmanager
def cycle_lock():
    with (CONTROL / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RetryFit("standing controller owns the cycle lock") from error
        yield


def take_census():
    manager = props(CADENCE, CADENCE_FIELDS)
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise RetryFit("standing cadence has not drained cleanly")
    if time_to_cadence() <= TIMEOUT + 90:
        raise RetryFit("less than 990 seconds to the next standing cadence")
    install, release_ref, release = live_release(manager)
    folder = BASE / f"horizon262-foundation-roster-212-91635541-verify-{time.time_ns()}"
    result = subprocess.run([release["roster"]["path"], str(folder), "--active-census"],
                            text=True, capture_output=True, timeout=60)
    if result.returncode and any(gate in result.stderr for gate in
                                 ("Foundation cadence lock is busy", "stale/future evidence")):
        raise RetryFit(result.stderr.strip())
    result.check_returncode()
    census = reference(folder / "roster.json")
    assert json.loads(result.stdout) == census
    return manager, install, release_ref, census


def checkpoint_support(owners, dispatch_ref):
    support = {
        DISPATCH: (Path(dispatch_ref["path"]), "owner", EVIDENCE),
        TOKEN_CONTROLLER: (TOKEN_CONTROLLER_LAUNCH, "owner", 128 << 20),
    }
    for unit in owners.keys() & CHECKPOINT_SUPPORT.keys():
        directory, kind, disk = CHECKPOINT_SUPPORT[unit]
        if kind == "dispatch":
            invocation = owners[unit]["InvocationID"]
            assert re.fullmatch(r"[0-9a-f]{32}", invocation), unit
            name = f"dispatch-{invocation}.json"
        else:
            name = "launch.json"
        support[unit] = (BASE / directory / name, "owner", disk)
    return support


def fresh_fit(closed, dispatch_ref, snapshot):
    manager, install, release_ref, census = snapshot
    if props(CADENCE, CADENCE_FIELDS) != manager or time_to_cadence() <= TIMEOUT + 30:
        raise RetryFit("cadence changed after the live census")
    roster = bound(census)
    shared = support_tools()
    try:
        support = checkpoint_support(shared["running"](), dispatch_ref)
        owners, guards, supplemental, support_disk, support_ram = shared["live_scope"](roster, support)
        assert {PRODUCER, WATCHER, GUARD, UNIT}.isdisjoint(owners.keys() | guards)
        siblings = CPUS | {cpu + 64 for cpu in CPUS}
        for owner in owners.values():
            assert owner["AllowedCPUs"] and not (shared["cpus"](owner["AllowedCPUs"]) & siblings), owner["Id"]
        for unit in guards:
            assert not shared["cpus"](props(unit, "AllowedCPUs")["AllowedCPUs"]) & siblings, unit
        for cpu in CPUS:
            mask = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
            assert shared["cpus"](mask) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                affinity = os.sched_getaffinity(int(task.name))
                assert len(affinity) == os.cpu_count() or not affinity & siblings or not (
                    task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        cap = roster["capacity"]
        assert cap["fits"]
        if cap["protected_226_suffix_state"] == "outside-quote":
            assert cap["pending_suffix226_disk_bytes"] == cap["pending_suffix226_memory_bytes"] == 0
            assert roster["active_suffix_226_registration"] is None
            fleet = bound(roster["fleet"], sealed=False)
            ready, = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
            assert ready["state"] == "ready-pair" and ready["archive_length"] > 0
            assert ready["archive_metadata_sha256"] == ready["sidecar_sha256"]
        else:
            assert cap["protected_226_suffix_state"] == "verified-closed"
        assert STATE.stat().st_dev == closed["archive"]["identity"]["device"] == roster["filesystem_device"]
        fs = os.statvfs(STATE)
        ram = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                   if line.startswith("MemAvailable:"))
        margins = {
            "disk": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) -
            cap["required_disk_bytes"] - support_disk - EVIDENCE,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - support_ram - MEMORY,
            "live_ram": min(ram, cap["available_memory_bytes"]) -
            cap["required_remaining_memory_bytes"] - support_ram - MEMORY,
        }
        assert min(margins.values()) >= 0, margins
        shared["assert_same_running"](owners, roster)
    except (AssertionError, KeyError) as error:
        raise RetryFit(f"fresh native resource gate: {error!r}") from error
    assert reference(install["path"]) == install and reference(release_ref["path"]) == release_ref
    if props(CADENCE, CADENCE_FIELDS) != manager or time_to_cadence() <= TIMEOUT + 30:
        raise RetryFit("cadence changed during the live fit")
    return dict(census=census, release=release_ref, owners=owners, margins=margins, supplemental=supplemental,
                cpus=sorted(CPUS), memory_bytes=MEMORY, evidence_bytes=EVIDENCE, runtime_seconds=TIMEOUT)


def collect(closure):
    result_ref = reference(STATE / "completion.json")
    result = bound(result_ref)
    launch_ref = reference(STATE / "launch.json")
    launch = bound(launch_ref)
    admission_ref = launch["admission"]
    assert bound(admission_ref)["closure"] == closure
    assert result["closure"] == closure and result["launch"] == launch_ref
    assert result["full_poh_verified"] is True and result["publication_authorized"] is False
    iid = launch["owner"]["InvocationID"]
    drained(UNIT)
    boot = bound(closure["terminal"])["boot_id"]
    success = clean_success(UNIT, iid, boot)
    return publish(STATE / "verified-drain.json", dict(completion=result_ref, launch=launch_ref,
                   verifier_invocation=iid, pid1_success=success, publication_authorized=False))


def dispatch(plan):
    owner = verify_owner(DISPATCH, DISPATCH_CPU, 1 << 30)
    closed = closed_inputs(plan)
    if (STATE / "completion.json").exists():
        return collect(closed)
    reader = qualify_reader(plan, require_install=True)
    dispatcher = publish(STATE / f"dispatch-{owner['InvocationID']}.json",
                         {"owner": owner, "publication_authorized": False})
    # The native census acquires the cycle lock. Recheck its owners and
    # cadence binding under the lock before admitting the verifier.
    snapshot = take_census()
    with cycle_lock():
        assert not (STATE / "admission.json").exists(), "recorded admission requires exact reconciliation"
        drained(UNIT)
        fit = fresh_fit(closed, dispatcher, snapshot)
        assert reference(TERMINAL) == closed["terminal"]
        admission = publish(STATE / "admission.json", dict(plan=PLAN, actor=reference(ACTOR), closure=closed,
                            reader=reader, fit=fit, publication_authorized=False))
        settings = ("AllowedCPUs=40-43", "CPUAffinity=40-43", "MemoryMax=8G", "MemorySwapMax=0", "TasksMax=40",
                    f"RuntimeMaxSec={TIMEOUT}", "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                    "NoNewPrivileges=yes", "UMask=0077", "OOMPolicy=kill", "Restart=no", "KillMode=control-group",
                    "LimitFSIZE=24M", f"ReadWritePaths={STATE}", "CapabilityBoundingSet=CAP_DAC_OVERRIDE",
                    "AmbientCapabilities=CAP_DAC_OVERRIDE")
        command = ["systemd-run", "--quiet", "--wait", "--service-type=exec", f"--unit={UNIT}",
                   *(f"--property={value}" for value in settings), "--",
                   "/usr/bin/python3", "-IB", str(ACTOR), "verify", admission["sha256"]]
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL)
        # Keep the shared lock until PID 1 admits the bounded actor.
        for _ in range(80):
            if (STATE / "launch.json").exists() or process.poll() is not None:
                break
            time.sleep(0.25)
        assert (STATE / "launch.json").exists(), "verifier did not provide its invocation-bound launch"
    assert process.wait(timeout=TIMEOUT + 10) == 0, "private verifier service failed"
    return collect(closed)


def verify_transcript(text, expected):
    for label, key in (("slots (blk+skipped)", "positions"), ("slot frames visited", "positions"), ("blocks", "blocks")):
        [count] = re.findall(rf"^  {re.escape(label)}:\s+([0-9,]+)$", text, re.M)
        assert int(count.replace(",", "")) == expected[key], label
    assert expected["positions"] - expected["blocks"] == expected["skipped_slots"]
    assert re.search(rf"^  PoH recompute: {expected['blocks']:,} OK, 0 mismatched$", text, re.M)
    assert "RESULT: OK: every block's PoH recomputes" in text
    assert f"CANONICAL TERMINAL OK: expected slot={expected['last_slot']} blockhash={expected['terminal_blockhash']}" in text


def verify(plan, admission_sha):
    owner = verify_owner(UNIT, "40-43", MEMORY)
    assert os.sched_getaffinity(0) == CPUS
    admission_ref = {"path": str(STATE / "admission.json"), "sha256": admission_sha}
    admission = bound(admission_ref)
    assert admission["plan"] == PLAN and admission["actor"] == reference(ACTOR)
    fit = admission["fit"]
    assert fit["cpus"] == sorted(CPUS) and fit["memory_bytes"] == MEMORY
    assert fit["runtime_seconds"] == TIMEOUT and min(fit["margins"].values()) >= 0
    closed = admission["closure"]
    assert reference(TERMINAL) == closed["terminal"]
    assert reference(closed["manifest"]["path"], sealed=False) == closed["manifest"]
    assert reference(plan["argv"][0]) == admission["reader"]["reader"]
    archive = Path(closed["archive"]["path"])
    assert plan["argv"][1] == str(archive) and admission["publication_authorized"] is False
    launch = publish(STATE / "launch.json", dict(admission=admission_ref, owner=owner, publication_authorized=False))
    stamp = closed["archive"]["identity"]
    stdout, stderr = STATE / "full.stdout", STATE / "full.stderr"
    with os.fdopen(os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        assert ident(os.fstat(stream.fileno())) == stamp
        assert hashlib.file_digest(stream, "sha256").hexdigest() == closed["archive"]["sha256"]
        publish(STATE / "archive-hashed.json", dict(launch=launch, archive=closed["archive"], publication_authorized=False))
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(plan["argv"], stdout=out, stderr=err, check=True, timeout=TIMEOUT - 30,
                           env={**os.environ, **plan["environment"]})
            for transcript in (out, err):
                transcript.flush()
                os.fsync(transcript.fileno())
        verify_transcript(stdout.read_text(), plan["expected"])
        stream.seek(0)
        assert hashlib.file_digest(stream, "sha256").hexdigest() == closed["archive"]["sha256"]
        assert ident(os.fstat(stream.fileno())) == ident(archive.stat()) == stamp
    assert reference(closed["manifest"]["path"], sealed=False) == closed["manifest"]
    assert reference(TERMINAL) == closed["terminal"]
    return publish(STATE / "completion.json", dict(closure=closed, launch=launch, full_poh_verified=True,
                   expected=plan["expected"], stdout=reference(stdout, sealed=False),
                   stderr=reference(stderr, sealed=False), publication_authorized=False))


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    plan = ready_plan()
    match sys.argv[1:]:
        case ["qualify"]:
            proof = qualify_reader(plan, require_install=True)
            manager = props(CADENCE, CADENCE_FIELDS)
            install, release_ref, _ = live_release(manager)
            support_tools()
            result = {"plan": PLAN, "reader": proof, "installation": install, "release": release_ref,
                      "next_cadence_seconds": time_to_cadence(), "terminal_present": TERMINAL.exists(),
                      "verification_admitted": False}
        case ["dispatch"]:
            result = dispatch(plan)
        case ["verify", admission_sha]:
            result = verify(plan, admission_sha)
        case _:
            raise AssertionError("unknown epoch 212 verification action")
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryFit as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from error
