"""Advance an exact private epoch 231 terminal through PoH and strict overlap."""

from datetime import datetime, timezone
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon231-99934488-retained-runtime-v1"
RELEASE = BASE / "horizon231-99934488-retained-fleet-v1/acceptance.json"
NEXT_RELEASE = BASE / "horizon264-114079612-retained-split-fleet-v1/acceptance.json"
NEXT_WATCHER = "epoch264-114079612-retained-split-terminal-v1.service"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
READER_HELPER = BASE / "horizon230-99625903-retained-verification-tools-v3/foundation_full_reader.py"
DISPATCH = BASE / "horizon-foundation-release-selection-v1/foundation_checkpoint_verification_v2.py"
READER_KIT = BASE / "horizon-foundation-reader-indexed-prefix-48aac1aea-v1"
READER_TREE = Path("/home/ubuntu/.jetstreamer-private/foundation-reader-indexed-prefix-48aac1aea")
PRODUCER = "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service"
WATCHER = "epoch231-99934488-retained-terminal-v1.service"
GUARD = "horizon-231-99934488-retained-protective-v1"
FIRST, LAST, POSITIONS, BLOCKS = 99_919_375, 99_934_488, 15_114, 13_900
ANCHOR = "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV"
END = "4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV"
ACCOUNTS = "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT"
CPUS = set(range(32, 36))
PHYSICAL = CPUS | {cpu + 64 for cpu in CPUS}
CPU_TEXT = "32-35"
DISK = 128 << 20
COMPLETION_SCHEMA = "foundation-epoch231-99934488-retained-private-poh-completion-v1"
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
DRAINED = {"ActiveState": "inactive", "ControlGroup": "", "MainPID": "0", "ControlPID": "0", "Job": ""}
ACTIVE = {"active", "activating", "deactivating"}
PHASES = {
    "poh": (STATE / "verification-run-v1", "qa-foundation-231-99934488-retained-private-verification-v1.service", 8 << 30, 480),
    "overlap": (STATE / "strict-overlap-run-v1", "qa-foundation-231-99934488-private-overlap-v1.service", 16 << 30, 600),
}


class ReplayFailed(Exception):
    """The exact producer has sealed a failed terminal."""


class Pending(Exception):
    """An admission dependency may clear without changing the scope."""


def pinned_code(path, digest):
    assert path.resolve() == path
    info = path.stat()
    assert info.st_uid == 0 and not info.st_mode & 0o222
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == digest
    return runpy.run_path(str(path))


ops = pinned_code(HELPER, "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b")
ref, bound, props, run, seal, closed, cpus = (
    ops[name] for name in ("ref", "bound", "props", "run", "seal", "closed", "cpus")
)
full_reader = pinned_code(READER_HELPER, "f0bd13c50395bd1ae859544e9de6e741a3442bd41e5de6f3ccc077ae2472256b")["checked_full_reader"]


def reader_proof():
    return full_reader(
        READER_KIT, "60f4077ac87ccdf8eb95c49d8ca56d6590bd4611a163b62d3f751a1552a847b5",
        "qa-foundation-reader-indexed-prefix-48aac1aea-v1.service", READER_TREE,
    )


def scope():
    registration = ref(STATE / "cadence-registration.json")
    launch = bound(registration)
    assert (launch["epoch"], launch["unit"]) == (231, PRODUCER)
    assert re.fullmatch("[0-9a-f]{32}", launch["invocation_id"])
    assert launch["profile"] == ref(STATE / "profile.json")
    assert launch["guard_plan"] == ref(STATE / "guard-plan.json")
    token = bound(launch["launch_token"])
    assert token["unit"] == PRODUCER and token["invocation_id"] == launch["invocation_id"]
    assert token["guard_plan"] == launch["guard_plan"]
    assert launch["canonical_epoch_publication_authorized"] is False
    watcher = bound(ref(STATE / "terminal-watcher.json"))
    assert watcher["unit"] == WATCHER and watcher["registration"] == registration
    assert re.fullmatch("[0-9a-f]{32}", watcher["watcher"]["InvocationID"])
    assert watcher["publication_authorized"] is False
    profile = bound(launch["profile"])
    assert (profile["first_slot"], profile["last_slot"], profile["run_root"]) == (FIRST, LAST, launch["run_root"])
    source = bound(profile["node_plan_inputs"]["hourly_source"])
    assert (source["epoch"], source["first_slot"], source["last_slot"]) == (231, FIRST, LAST)
    assert (source["positions"], source["total_recorded_blocks"]) == (POSITIONS, BLOCKS)
    assert source["retained_bootstrap_slot"] == FIRST - 1
    assert source["blocks"]["terminal"]["blockhash"] == END
    assert source["expected_end_accounts_hash"] == ACCOUNTS
    acceptance = bound(watcher["acceptance"])
    assert acceptance["publication_authorized"] is False
    assert ref(watcher["artifact"]["path"]) == watcher["artifact"] == acceptance["artifacts"]["horizon266-overlap-compare"]
    archive = Path(profile["run_root"]) / f"output/epoch-231-slots-{FIRST}-{LAST}.jet"
    return registration, launch, watcher, archive


def identity(info):
    return dict(bytes=info.st_size, ctime_ns=info.st_ctime_ns, device=info.st_dev,
                inode=info.st_ino, mtime_ns=info.st_mtime_ns)


def checked_terminal():
    registration, launch, watcher, archive_path = scope()
    invocation = launch["invocation_id"]
    for unit in (PRODUCER, WATCHER):
        state = props(unit, ",".join(DRAINED))
        if state["ActiveState"] in ACTIVE or state["Job"]:
            raise Pending(f"{unit} is still draining")
        assert state == DRAINED and not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), state
    terminal_ref = ref(STATE / "terminal.json")
    terminal = bound(terminal_ref)
    assert terminal["schema"] == "foundation-epoch231-hourly-terminal-v1"
    assert (terminal["epoch"], terminal["unit"], terminal["invocation_id"]) == (231, PRODUCER, invocation)
    assert terminal["launch"] == registration and terminal["publication_authorized"] is False
    if terminal["failure"] is not None:
        raise ReplayFailed(terminal_ref, terminal["failure"])
    assert terminal["guard_drained"] is True
    assert terminal["producer"]["ExecMainStatus"] == "0" and terminal["producer"]["Result"] == "success"
    assert terminal["producer"]["InvocationID"] == invocation
    assert props(GUARD + ".timer", "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    guard = props(GUARD + ".service", "ActiveState,ControlGroup,MainPID,ControlPID,Job,InvocationID,Result")
    assert guard == {key: terminal["guard"][key] for key in guard}
    assert guard["ActiveState"] in {"inactive", "failed"}
    assert all(guard[key] == value for key, value in DRAINED.items() if key != "ActiveState")
    assert not (Path("/sys/fs/cgroup/system.slice") / (GUARD + ".service")).exists()
    _, producer_cursor = closed(PRODUCER, invocation)
    _, watcher_cursor = closed(WATCHER, watcher["watcher"]["InvocationID"])
    private = terminal["private_output"]
    block, archive, manifest = (private[key] for key in ("terminal_checkpoint", "archive", "manifest"))
    assert (block["slot"], block["last_blockhash"], block["accounts_hash"]) == (LAST, END, ACCOUNTS)
    assert archive["path"] == str(archive_path) and manifest["path"] == str(archive_path) + ".segment.json"
    for item in (archive, manifest):
        path = Path(item["path"])
        assert path.resolve() == path and identity(path.lstat()) == item["identity"]
    manifest_bytes = Path(manifest["path"]).read_bytes()
    assert sha256(manifest_bytes).hexdigest() == manifest["sha256"]
    decoded = json.loads(manifest_bytes)
    assert decoded["archive_sha256"] == archive["sha256"] and decoded["terminal"] == block
    assert (decoded["epoch"], decoded["output_slot_start"], decoded["output_slot_count"]) == (231, FIRST, POSITIONS)
    assert decoded["bootstrap"]["last_blockhash"] == ANCHOR
    assert decoded["worker_executable_sha256"] == launch["worker"]["sha256"]
    return {"registration": registration, "terminal": terminal_ref, "archive": archive, "manifest": manifest,
            "comparator": watcher["artifact"], "producer_invocation": invocation, "pid1_success_cursors": [producer_cursor, watcher_cursor]}


def active_release():
    reference = ref(RELEASE)
    assert reference["sha256"] == "42973958eb97d16015a786a74755149aff009b9af17270c4b8b860823954c974"
    release = bound(reference)
    assert ref(release["binding"]["path"]) == release["binding"]
    assert ref(release["roster"]["path"]) == release["roster"]
    qualification = bound(release["qualification"])
    assert qualification["same_cutoff_equivalent"] and not qualification["admission_issued"]
    assert qualification["artifacts"]["horizon-native262-foundation-roster"] == release["roster"]
    assert release["publication_authorized"] is qualification["publication_authorized"] is False
    current = props(ops["CADENCE"], "ExecStart")["ExecStart"]
    if release["binding"]["path"] + " run" in current:
        return reference, release
    successor_reference = ref(NEXT_RELEASE) if NEXT_RELEASE.is_file() else None
    if successor_reference is None:
        raise Pending("Standing cadence no longer uses an accepted successor roster")
    successor = bound(successor_reference)
    if successor["binding"]["path"] + " run" not in current:
        raise Pending("Standing cadence no longer uses an accepted successor roster")
    assert successor["schema"] == "foundation-epoch264-114079612-retained-split-fleet-release-v1"
    assert successor["previous_release"] == reference and successor["previous_binding"] == release["binding"]
    assert successor["previous_fleet"] == release["fleet"]
    assert successor["publication_authorized"] is successor["admission_authorized"] is False
    assert all(ref(successor[key]["path"]) == successor[key] for key in ("binding", "roster"))
    proof = bound(successor["qualification"])
    assert proof["schema"] == "foundation-epoch264-114079612-retained-split-fleet-shadow-v1"
    assert proof["same_cutoff_equivalent"] and proof["roster"] == successor["roster"]
    assert proof["publication_authorized"] is proof["admission_issued"] is False
    return successor_reference, successor


def check_window(release, seconds):
    cadence = props(ops["CADENCE"], "ActiveState,Job,ExecStart,Result")
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        raise Pending("Standing cadence is active or has no accepted completion")
    if release["binding"]["path"] + " run" not in cadence["ExecStart"]:
        raise Pending("Standing cadence no longer uses this qualified roster")
    assert props(ops["TIMER"], "ActiveState,InvocationID") == {
        "ActiveState": "active", "InvocationID": ops["TIMER_IID"]}
    tick = run("busctl", "get-property", "org.freedesktop.systemd1",
               "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
               "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    if int(tick.split()[1]) / 1e6 - time.monotonic() <= seconds + 90:
        raise Pending("Next observation is too close for the bounded verifier")
    return cadence


def admit(phase, evidence, predecessor):
    directory, unit, ram, seconds = PHASES[phase]
    release_ref, release = active_release()
    cadence = check_window(release, seconds)
    reader = None
    if phase == "poh":
        dispatch = pinned_code(DISPATCH, "b709312fd013aabe673202cee394565698b1257cd852a6679552649367600be8")
        env = dispatch["ssh_environment"]()
        subprocess.run(["/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/bin/git", "-C", str(READER_TREE),
                        "fetch", "origin", "account-updates"], env=env, check=True, timeout=35)
        reader = reader_proof()
    request = BASE / f"horizon262-foundation-roster-231-99934488-{phase}-{time.time_ns()}"
    census = subprocess.run([release["roster"]["path"], str(request), "--active-census"],
                            text=True, capture_output=True, timeout=80)
    if census.returncode:
        raise Pending(f"Fresh native census failed: {census.stderr.strip()}")
    quote = json.loads(census.stdout)
    assert quote == ref(request / "roster.json")
    roster = bound(quote)
    capacity = roster["capacity"]
    if not capacity["fits"]:
        raise Pending(f"Protected roster does not fit: {quote}")
    assert not roster["admission_issued"] and not roster["publication_authorized"]
    assert PRODUCER not in roster["owners"]
    if capacity["protected_226_suffix_state"] != "verified-closed":
        assert capacity["protected_226_suffix_state"] == "outside-quote"
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
        fleet = bound(roster["fleet"], sealed=False)
        assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Pending("Standing cadence lock is busy") from None
        if check_window(release, seconds) != cadence or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
            raise Pending("Standing cadence changed during admission")
        owners = {name: props(name, FIELDS) for name in roster["owners"]}
        if any(actor != {key: roster["owners"][name]["systemd"][key] for key in actor}
               for name, actor in owners.items()):
            raise Pending("A native owner changed during admission")
        guards = {}
        for item in roster["periodic_guards"].values():
            assert props(item["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState": "active", "InvocationID": item["timer_invocation_id"], "Unit": item["unit"]}
            guards[item["unit"]] = props(item["unit"], "AllowedCPUs")
        live = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
                "--state=running,activating", "--no-legend", "--plain", "--no-pager").splitlines()
                if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
        try:
            support = ops["supplemental"](live - {NEXT_WATCHER}, owners, guards)
        except AssertionError as error:
            if error.args and isinstance(error.args[0], str) and error.args[0] in live - owners.keys() - guards.keys():
                raise Pending(f"Unclassified live support owner: {error.args[0]}") from None
            raise
        if NEXT_WATCHER in live - owners.keys():
            state = NEXT_RELEASE.parent.with_name("horizon264-114079612-retained-split-v1")
            watcher_ref = ref(state / "terminal-watcher.json")
            proof = bound(watcher_ref)
            owner = props(NEXT_WATCHER, FIELDS)
            if owner["ActiveState"] != "active" or any(owner[key] != value for key, value in proof["watcher"].items()):
                raise Pending("The epoch 264 terminal watcher changed during admission")
            assert proof["unit"] == NEXT_WATCHER and proof["registration"] == ref(state / "cadence-registration.json")
            assert proof["publication_authorized"] is False
            assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("45", str(2 << 30), "0")
            support[NEXT_WATCHER] = {"owner": owner, "receipt": watcher_ref, "disk_bytes": 64 << 20}
        if any(not cpus(row["AllowedCPUs"]).isdisjoint(PHYSICAL)
               for row in (*owners.values(), *guards.values(), *(item["owner"] for item in support.values()))):
            raise Pending("Verifier physical CPUs are occupied")
        for cpu in CPUS:
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL) and (task / "cmdline").read_bytes():
                    raise Pending(f"Verifier physical CPUs have an affine task: {task}")
            except (FileNotFoundError, ProcessLookupError):
                continue
        fs = os.statvfs(STATE)
        extra_disk = DISK + sum(item["disk_bytes"] for item in support.values())
        extra_ram = ram + sum(int(item["owner"]["MemoryMax"]) for item in support.values())
        margins = {
            "home": min(capacity["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - capacity["required_disk_bytes"] - extra_disk,
            "hard_ram": capacity["host_total_memory_bytes"] - capacity["required_hard_memory_bytes"] - extra_ram,
            "live_ram": capacity["available_memory_bytes"] - capacity["required_remaining_memory_bytes"] - extra_ram,
        }
        assert STATE.stat().st_dev == roster["filesystem_device"]
        if min(margins.values()) < 0:
            raise Pending(f"Verifier does not fit protected resources: {margins}")
        assert props(unit, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        assert ref(evidence["terminal"]["path"]) == evidence["terminal"] and ref(release_ref["path"]) == release_ref
        directory.mkdir(mode=0o700)
        actor = ref(Path(__file__).resolve())
        admission = seal(directory / "admission.json", {
            **evidence, "phase": phase, "reader": reader, "predecessor": predecessor, "release": release_ref,
            "census": quote, "margins": margins, "support": support, "memory_bytes": ram, "disk_bytes": DISK,
            "cpus": sorted(CPUS), "runtime_maximum_seconds": seconds, "actor": actor, "publication_authorized": False,
        })
        options = ("OnSuccess=checkpoint-foundation-231-99934488-verify.service", f"AllowedCPUs={CPU_TEXT}", f"CPUAffinity={CPU_TEXT}", f"MemoryMax={ram}", "MemorySwapMax=0",
                   f"RuntimeMaxSec={seconds}", "TasksMax=40", "NoNewPrivileges=yes", "PrivateNetwork=yes",
                   "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={directory}",
                   "TemporaryFileSystem=/tmp:size=256M,noswap,mode=1777", "UMask=0077", "OOMPolicy=kill")
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + unit,
            *("--property=" + option for option in options), "--", "/usr/bin/python3", "-IB",
            actor["path"], "execute", phase, admission["sha256"])
        owner = props(unit, FIELDS)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == CPU_TEXT
        assert owner["MemoryMax"] == str(ram) and owner["MemorySwapMax"] == "0"
        receipt = seal(directory / "launch.json", {"admission": admission, "owner": owner, "publication_authorized": False})
        print(json.dumps(receipt), flush=True)


def check_counters(text):
    for label, count in (("slots (blk+skipped)", POSITIONS), ("slot frames visited", POSITIONS), ("blocks", BLOCKS)):
        [counter] = re.findall(rf"^  {re.escape(label)}:\s+([0-9,]+)$", text, re.M)
        assert int(counter.replace(",", "")) == count, label
    assert re.search(rf"^  PoH recompute: {BLOCKS:,} OK, 0 mismatched$", text, re.M)
    assert "RESULT: OK: every block's PoH recomputes" in text
    assert f"CANONICAL TERMINAL OK: expected slot={LAST} blockhash={END}" in text


def execute(phase, digest):
    directory, unit, ram, seconds = PHASES[phase]
    admission = ref(directory / "admission.json")
    assert admission["sha256"] == digest
    terms = bound(admission)
    assert terms["phase"] == phase and terms["publication_authorized"] is False
    assert terms["actor"] == ref(Path(__file__).resolve()) and os.sched_getaffinity(0) == CPUS
    invocation = os.environ["INVOCATION_ID"]
    start = datetime.now(timezone.utc).isoformat()
    launch_path = directory / "launch.json"
    deadline = time.monotonic() + 20
    while True:
        try:
            launch = bound(ref(launch_path))
            break
        except (FileNotFoundError, json.JSONDecodeError):
            assert time.monotonic() < deadline, "missing verifier invocation receipt"
            time.sleep(0.2)
    assert launch["admission"] == admission and launch["owner"] == props(unit, FIELDS)
    assert launch["owner"]["InvocationID"] == invocation and launch["owner"]["MainPID"] == str(os.getpid())
    assert launch["owner"]["MemoryMax"] == str(ram)
    evidence = checked_terminal()
    assert all(terms[key] == value for key, value in evidence.items())
    archive = evidence["archive"]
    stdout, stderr = directory / "full.stdout", directory / "full.stderr"
    with stdout.open("xb") as out, stderr.open("xb") as err:
        if phase == "poh":
            current = reader_proof()
            assert current == terms["reader"]
            path = Path(archive["path"])
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
                assert identity(os.fstat(stream.fileno())) == archive["identity"]
                assert file_digest(stream, "sha256").hexdigest() == archive["sha256"]
                fd = stream.fileno()
                subprocess.run([current["reader"]["path"], f"/proc/self/fd/{fd}", "--full", "--threads", "4",
                                "--anchor", str(FIRST - 1), ANCHOR, "--expected-terminal", str(LAST), END],
                               pass_fds=(fd,), stdout=out, stderr=err, check=True, timeout=seconds - 30,
                               env={**os.environ, "RUST_MIN_STACK": "67108864"})
                assert identity(os.fstat(stream.fileno())) == identity(path.lstat()) == archive["identity"]
        else:
            previous = ref(PHASES["poh"][0] / "verified-drain.json")
            assert previous == terms["predecessor"]
            subprocess.run([evidence["comparator"]["path"], "compare-hourly231-99934488-overlap",
                            evidence["terminal"]["sha256"], evidence["registration"]["sha256"], previous["sha256"]],
                           stdout=out, stderr=err, check=True, timeout=seconds - 30)
        for log in (out, err):
            log.flush()
            os.fsync(log.fileno())
    assert evidence == checked_terminal()
    if phase == "poh":
        check_counters(stdout.read_text())
        result = {"schema": COMPLETION_SCHEMA, "positions": POSITIONS, "blocks": BLOCKS,
                  "verified": True, "full_poh_verified": True, "reader": terms["reader"]}
    else:
        result = json.loads(stdout.read_bytes())
        assert result["schema"] == "foundation-epoch231-99934488-private-overlap-v1"
        assert (result["first"], result["last"], result["positions"]) == (FIRST, 99_926_737, 7_363)
        assert result["successor_invocation"] == evidence["producer_invocation"] and result["successor_archive"] == archive
        assert result["publication_authorized"] is False
    seal(directory / "completion.json", {
        **result, "epoch": 231, "producer_invocation": evidence["producer_invocation"], "verifier_invocation": invocation,
        "terminal": evidence["terminal"], "archive": archive, "manifest": evidence["manifest"],
        "stdout": ref(stdout), "stderr": ref(stderr), "started_at": start,
        "completed_at": datetime.now(timezone.utc).isoformat(), "publication_authorized": False,
    })


def advance(phase, evidence, predecessor=None):
    directory, unit, _, _ = PHASES[phase]
    if not directory.exists():
        admit(phase, evidence, predecessor)
        return None
    if props(unit, "ActiveState")["ActiveState"] in ACTIVE:
        raise Pending(f"{unit} is running")
    launch_ref = ref(directory / "launch.json")
    launch = bound(launch_ref)
    assert launch["admission"] == ref(directory / "admission.json")
    terms = bound(launch["admission"])
    assert terms["predecessor"] == predecessor and all(terms[key] == value for key, value in evidence.items())
    assert launch["publication_authorized"] is terms["publication_authorized"] is False
    owner = launch["owner"]
    assert owner["Id"] == unit
    _, cursor = closed(unit, owner["InvocationID"])
    completion_ref = ref(directory / "completion.json")
    completion = bound(completion_ref)
    assert completion["verifier_invocation"] == owner["InvocationID"] and completion["producer_invocation"] == evidence["producer_invocation"]
    assert completion["publication_authorized"] is False and completion["epoch"] == 231
    assert all(completion[key] == evidence[key] for key in ("terminal", "archive", "manifest"))
    if phase == "poh":
        assert completion["schema"] == COMPLETION_SCHEMA
        assert completion["full_poh_verified"] is completion["verified"] is True
        assert (completion["positions"], completion["blocks"]) == (POSITIONS, BLOCKS)
    else:
        assert completion["schema"] == "foundation-epoch231-99934488-private-overlap-v1"
        assert (completion["first"], completion["last"], completion["positions"]) == (FIRST, 99_926_737, 7_363)
    drain_path = directory / "verified-drain.json"
    drain = {"launch": launch_ref, "completion": completion_ref,
             "pid1_success_cursor": cursor, "publication_authorized": False}
    if drain_path.exists():
        reference = ref(drain_path)
        assert bound(reference) == drain
        return reference
    reference = seal(drain_path, drain)
    print(json.dumps(reference), flush=True)
    return reference


def reconcile():
    with (STATE / "verify-transition.lock").open("ab") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if not (STATE / "terminal.json").is_file():
            print("Waiting for the exact terminal receipt", flush=True)
            return
        try:
            evidence = checked_terminal()
            if verified := advance("poh", evidence):
                advance("overlap", evidence, verified)
        except Pending as error:
            print(str(error), flush=True)
        except ReplayFailed as error:
            terminal, failure = error.args
            halted = STATE / "verification-halted.json"
            if not halted.exists():
                seal(halted, {"terminal": terminal, "failure": failure, "publication_authorized": False})
            print(f"Replay closed without checkpoint proof: {failure}", flush=True)


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["check-static"]:
            registration, _, watcher, _ = scope()
            print(json.dumps({"registration": registration, "comparator": watcher["artifact"], "reader": reader_proof(),
                              "roster_release": active_release()[0]}))
        case ["reconcile"]:
            reconcile()
        case ["execute", phase, digest]:
            execute(phase, digest)
        case _:
            raise SystemExit("expected check-static, reconcile, or execute PHASE DIGEST")
