"""Admit the bounded comparison of the two verified epoch 230 archives."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
BUILD = BASE / "horizon230-99625903-overlap-build-v1"
STATE = BASE / "horizon230-99625903-retained-overlap-prospect-v1"
RETRY = "--retry-timeout" in sys.argv[1:]
if RETRY:
    sys.argv.remove("--retry-timeout")
RUN = STATE / ("comparison-v2" if RETRY else "comparison-v1")
PROSPECT_SHA = "78689457f32d9644e74221ec770510e517a41040dd7df6604994b4680a8d9346"
FIT_ACTOR = BASE / "horizon231-99934488-retained-verification-tools-v1/epoch231_99934488_verify.py"
ORIGINAL_UNIT = "qa-foundation-230-99625903-strict-overlap-v1.service"
UNIT = ORIGINAL_UNIT.replace("-v1", "-v2") if RETRY else ORIGINAL_UNIT
CPU_TEXT = "32-35"
CPUS = set(range(32, 36))
PHYSICAL = CPUS | {cpu + 64 for cpu in CPUS}
RAM, DISK, SECONDS = 16 << 30, 64 << 20, 990 if RETRY else 600

with FIT_ACTOR.open("rb") as stream:
    assert file_digest(stream, "sha256").hexdigest() == "4ef0caab86f200659c256d0da1de0b860bb8a2de05969a72276403f7894e0f29"
fit = runpy.run_path(str(FIT_ACTOR))
ops, ref, bound, props, run, seal, closed, cpus, Pending = (
    fit[key] for key in ("ops", "ref", "bound", "props", "run", "seal", "closed", "cpus", "Pending")
)
ACTIVE = fit["ACTIVE"]
FIELDS = fit["FIELDS"]


def inputs():
    prospect = ref(STATE / "scope.json")
    assert prospect["sha256"] == PROSPECT_SHA
    scope = bound(prospect)
    assert scope["publication_authorized"] is False and scope["epoch"] == 230
    assert (scope["first_slot"], scope["last_overlap_slot"], scope["positions"], scope["blocks"]) == (
        99_603_084, 99_618_434, 15_351, 14_200,
    )
    build = ref(BUILD / "qualified-build.json")
    evidence = bound(build)
    assert evidence["tests_passed"] == 87 and evidence["tests_ignored"] == 2
    assert evidence["publication_authorized"] is False
    assert evidence["build_recipe"] == ref(BUILD / "build-recipe.json")
    assert evidence["binary"] == ref(BUILD / "horizon266-overlap-compare")
    assert evidence["pid1_success_cursor"]
    return prospect, build, evidence["binary"]


def read_census(release):
    request = BASE / f"horizon262-foundation-roster-230-overlap-{time.time_ns()}"
    capture = subprocess.run([release["roster"]["path"], str(request), "--active-census"],
                             capture_output=True, text=True, timeout=80)
    if capture.returncode:
        raise Pending(f"Fresh native census refused the overlap: {capture.stderr.strip()}")
    reference = json.loads(capture.stdout)
    assert reference == ref(request / "roster.json")
    roster = bound(reference)
    if not roster["capacity"]["fits"]:
        raise Pending(f"Protected roster does not fit: {reference}")
    assert roster["admission_issued"] is roster["publication_authorized"] is False
    fleet = bound(roster["fleet"], sealed=False)
    assert (fleet["first_epoch"], fleet["last_epoch"]) == (201, 300)
    [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
    assert pair["state"] == "ready-pair" and pair["archive_metadata_sha256"] == pair["sidecar_sha256"]
    return reference, roster


def measure(roster):
    owners = {name: props(name, FIELDS) for name in roster["owners"]}
    if any(actor != {key: roster["owners"][name]["systemd"][key] for key in actor}
           for name, actor in owners.items()):
        raise Pending("A protected actor changed after the census")
    guards = {}
    for periodic in roster["periodic_guards"].values():
        assert props(periodic["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": periodic["timer_invocation_id"], "Unit": periodic["unit"]}
        guards[periodic["unit"]] = props(periodic["unit"], "AllowedCPUs")
    live = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--no-legend", "--plain", "--no-pager").splitlines()
            if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    watcher = fit["WATCHER"]
    try:
        support = ops["supplemental"](live - {watcher}, owners, guards)
    except AssertionError as error:
        if error.args and isinstance(error.args[0], str) and error.args[0] in live - owners.keys() - guards.keys():
            raise Pending(f"Unclassified live auxiliary owner: {error.args[0]}") from None
        raise
    if watcher in live and watcher not in owners:
        registration, _, staged, _ = fit["scope"]()
        actor = props(watcher, FIELDS)
        assert staged["registration"] == registration and staged["unit"] == watcher
        assert all(actor[key] == expected for key, expected in staged["watcher"].items())
        assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == ("9", str(2 << 30), "0")
        support[watcher] = {"owner": actor, "disk_bytes": 64 << 20}
    if any(not cpus(owner["AllowedCPUs"]).isdisjoint(PHYSICAL)
           for owner in (*owners.values(), *guards.values(), *(entry["owner"] for entry in support.values()))):
        raise Pending("Overlap CPU siblings are booked")
    for cpu in CPUS:
        assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            if len(affinity) != os.cpu_count() and not affinity.isdisjoint(PHYSICAL) and (task / "cmdline").read_bytes():
                raise Pending(f"Overlap CPU siblings have an affine task: {task}")
        except (FileNotFoundError, ProcessLookupError):
            continue
    capacity = roster["capacity"]
    fs = os.statvfs(STATE)
    assert STATE.stat().st_dev == roster["filesystem_device"]
    memory = RAM + sum(int(entry["owner"]["MemoryMax"]) for entry in support.values())
    disk = DISK + sum(entry["disk_bytes"] for entry in support.values())
    available = {row.split()[0]: int(row.split()[1]) * 1024 for row in Path("/proc/meminfo").read_text().splitlines()
                 if row.startswith(("MemTotal:", "MemAvailable:"))}
    margins = {
        "home": min(capacity["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - capacity["required_disk_bytes"] - disk,
        "hard_ram": min(capacity["host_total_memory_bytes"], available["MemTotal:"]) - capacity["required_hard_memory_bytes"] - memory,
        "available_ram": min(capacity["available_memory_bytes"], available["MemAvailable:"]) - capacity["required_remaining_memory_bytes"] - memory,
    }
    if min(margins.values()) < 0:
        raise Pending(f"Overlap shortfall against protected resources: {margins}")
    return margins, support


def timeout_basis():
    if not RETRY:
        return None
    prior = STATE / "comparison-v1"
    failure = ref(prior / "failure.json")
    evidence = bound(failure)
    assert evidence["publication_authorized"] is False
    launch = bound(evidence["launch"])
    assert evidence["launch"] == ref(prior / "launch.json") and launch["owner"]["Id"] == ORIGINAL_UNIT
    admission = bound(launch["admission"])
    assert launch["admission"] == ref(prior / "admission.json")
    assert admission["runtime_seconds"] == 600
    assert tuple(admission[key] for key in ("scope", "build", "binary")) == inputs()
    invocation = launch["owner"]["InvocationID"]
    owner = evidence["owner"]
    assert owner["InvocationID"] == invocation and owner["MainPID"] == "0"
    assert owner["ControlGroup"] == owner["Job"] == "" and owner["ActiveState"] == "failed"
    assert not (prior / "completion.json").exists()
    assert not (Path("/sys/fs/cgroup/system.slice") / ORIGINAL_UNIT).exists()
    log = run("journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_INVOCATION_ID={invocation}")
    if not (owner["Result"] == "exit-code" and owner["ExecMainStatus"] == "1"
            and "subprocess.TimeoutExpired:" in log and "timed out after 580 seconds" in log):
        raise Pending("Prior overlap did not hit its execution timeout")
    return failure


def admit():
    previous_timeout = timeout_basis()
    prospect, build, binary = inputs()
    release_ref, release = fit["active_release"]()
    cadence = fit["check_window"](release, SECONDS)
    # Dispatch the previously queued protected replay before booking new work.
    if props("checkpoint-foundation-231-99934488-network-retry.service", "ActiveState,Job") != {
        "ActiveState": "inactive", "Job": "",
    }:
        raise Pending("Epoch 231 readmission is still taking its capacity window")
    census, roster = read_census(release)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Pending("Standing operation lock is held") from None
        if fit["check_window"](release, SECONDS) != cadence or not 0 <= time.time() - roster["recorded_unix_seconds"] < 90:
            raise Pending("Standing cadence changed during overlap admission")
        margins, support = measure(roster)
        assert (prospect, build, binary) == inputs()
        assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        RUN.mkdir(mode=0o700)
        actor = ref(Path(__file__).resolve())
        receipt = seal(RUN / "admission.json", {
            "schema": "foundation-epoch230-99625903-strict-overlap-admission-v1",
            "scope": prospect, "build": build, "binary": binary, "roster": census, "release": release_ref,
            "support": support, "margins": margins, "actor": actor, "cpus": sorted(CPUS),
            "memory_bytes": RAM, "disk_bytes": DISK, "runtime_seconds": SECONDS, "previous_timeout": previous_timeout,
            "publication_authorized": False,
        })
        options = (f"AllowedCPUs={CPU_TEXT}", f"CPUAffinity={CPU_TEXT}", f"MemoryMax={RAM}", "MemorySwapMax=0",
                   f"RuntimeMaxSec={SECONDS}", "LimitFSIZE=16M", "TasksMax=40", "NoNewPrivileges=yes", "PrivateNetwork=yes",
                   "ProtectSystem=strict", "ProtectHome=read-only", f"ReadWritePaths={RUN}",
                   "TemporaryFileSystem=/tmp:size=256M,noswap,mode=1777", "UMask=0077", "OOMPolicy=kill")
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
            *("--property=" + option for option in options), "--", "/usr/bin/python3", "-IB",
            actor["path"], "execute", receipt["sha256"], *(("--retry-timeout",) if RETRY else ()))
        owner = props(UNIT, FIELDS)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == CPU_TEXT
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        print(json.dumps(seal(RUN / "launch.json", {
            "admission": receipt, "owner": owner, "publication_authorized": False,
        })), flush=True)


def execute(digest):
    admission = ref(RUN / "admission.json")
    assert admission["sha256"] == digest
    terms = bound(admission)
    assert terms["actor"] == ref(Path(__file__).resolve()) and os.sched_getaffinity(0) == CPUS
    assert terms["publication_authorized"] is False and terms["previous_timeout"] == timeout_basis()
    assert tuple(terms[key] for key in ("scope", "build", "binary")) == inputs()
    deadline = time.monotonic() + 15
    while True:
        try:
            launch = bound(ref(RUN / "launch.json"))
            break
        except (FileNotFoundError, json.JSONDecodeError):
            assert time.monotonic() < deadline
            time.sleep(0.2)
    invocation = os.environ["INVOCATION_ID"]
    assert launch["admission"] == admission and launch["owner"] == props(UNIT, FIELDS)
    assert launch["owner"]["InvocationID"] == invocation and launch["owner"]["MainPID"] == str(os.getpid())
    stdout, stderr = RUN / "comparison.stdout", RUN / "comparison.stderr"
    with stdout.open("xb") as report, stderr.open("xb") as log:
        result = subprocess.run([terms["binary"]["path"], "compare-hourly230-99625903-retained-overlap", PROSPECT_SHA],
                                stdout=report, stderr=log, timeout=SECONDS - 20,
                                env={**os.environ, "RUST_MIN_STACK": "67108864", "RAYON_NUM_THREADS": "2"})
        for stream in (report, log):
            stream.flush()
            os.fsync(stream.fileno())
    result.check_returncode()
    body = json.loads(stdout.read_bytes())
    assert body["scope"] == terms["scope"] and body["publication_authorized"] is False
    assert body["schema"] == "foundation-epoch230-99625903-private-overlap-v1"
    assert (body["first"], body["last"], body["positions"], body["blocks"]) == (99_603_084, 99_618_434, 15_351, 14_200)
    print(json.dumps(seal(RUN / "completion.json", {
        **body, "invocation_id": invocation, "launch": ref(RUN / "launch.json"), "stdout": ref(stdout), "stderr": ref(stderr),
    })), flush=True)


def reconcile():
    with (STATE / "comparison-transition.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not RUN.exists():
            admit()
            return
        if props(UNIT, "ActiveState")["ActiveState"] in ACTIVE:
            raise Pending("Strict overlap verification is running")
        launch = ref(RUN / "launch.json")
        invocation = bound(launch)["owner"]["InvocationID"]
        owner = props(UNIT, "ActiveState,Result,InvocationID,ExecMainStatus,ControlGroup,MainPID,Job")
        if owner["ActiveState"] == "failed":
            assert owner["InvocationID"] == invocation and owner["MainPID"] == "0"
            assert owner["ControlGroup"] == owner["Job"] == ""
            stderr = RUN / "comparison.stderr"
            failure = RUN / "failure.json"
            if not failure.exists():
                print(json.dumps(seal(failure, {"launch": launch, "owner": owner,
                    "stderr": ref(stderr) if stderr.is_file() else None, "publication_authorized": False})), flush=True)
            return
        _, cursor = closed(UNIT, invocation)
        completion = ref(RUN / "completion.json")
        result = bound(completion)
        assert result["launch"] == launch and result["invocation_id"] == invocation
        drain = RUN / "verified-drain.json"
        body = {"launch": launch, "completion": completion,
                "pid1_success_cursor": cursor, "publication_authorized": False}
        if drain.is_file():
            assert bound(ref(drain)) == body
        else:
            print(json.dumps(seal(drain, body)), flush=True)


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["check-static"]:
            print(json.dumps(inputs()))
        case ["reconcile"]:
            try:
                reconcile()
            except (Pending, BlockingIOError) as error:
                print(str(error), flush=True)
        case ["execute", digest]:
            execute(digest)
        case _:
            raise SystemExit("expected check-static, reconcile, or execute DIGEST")
