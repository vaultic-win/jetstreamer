"""Admit the independent epoch 230 verifier after exact guarded replay closure."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
STATE = BASE / "horizon230-99625903-retained-runtime-v1"
RUN = STATE / "verification-run-v1"
ACTOR = KIT / "verify-230.py"
RELEASE = BASE / "horizon230-99625903-retained-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
CPUS = set(range(32, 36))
PHYSICAL = CPUS | {cpu + 64 for cpu in CPUS}
RAM = 8 << 30
DISK = 64 << 20
RUNTIME = 480
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
DRAINED = {"ActiveState":"inactive", "MainPID":"0", "ControlPID":"0", "ControlGroup":"", "Job":""}
CADENCE_FIELDS = "ActiveState,Job,ExecStart,Result"

ops = runpy.run_path(str(HELPER))
ref, bound, props, seal, run = (ops[k] for k in ("ref","bound","props","seal","run"))
assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
assert ref(ACTOR)["sha256"] == "b82d75349c9bd4d4a7f38034c2aff40a93898d7562ceddd6261995156f3062c2"
actor = runpy.run_path(str(ACTOR))
assert actor["digest"](actor["PRIOR"]) == actor["SUPPORT_SHA"]
shared = runpy.run_path(str(actor["PRIOR"]))
assert os.geteuid() == 0 and __debug__
os.umask(0o077)
release_ref = ref(RELEASE)
assert release_ref["sha256"] == "0668e36abf404ca9d1894ca9dbc39c2385edce25e1ba6a6e0d2b2e8ff03a5f2f"
release = bound(release_ref)
assert release["roster"] == ref(release["roster"]["path"])
assert release["binding"] == ref(release["binding"]["path"])
qualification = bound(release["qualification"])
assert qualification["roster"] == release["roster"] and qualification["same_cutoff_equivalent"]
assert not qualification["admission_issued"] and not qualification["publication_authorized"]
prep, preparation, reader = actor["static_inputs"](shared)
unit, producer, watcher = (actor[k] for k in ("UNIT","PRODUCER","WATCHER"))
guard = actor["GUARD"] + ".service"
timer = actor["GUARD"] + ".timer"
terminal_path = STATE / "terminal.json"

class WaitForWindow(Exception):
    pass


baseline_release_ref = release_ref
resolver = BASE / "horizon-foundation-release-selection-v1/active_foundation_release.py"
assert ref(resolver)["sha256"] == "dfa96735e07e3dccfaa8a466cdedfb6696fa3bb3b877f48be26bbe0ff9f9a052"
installed_release = runpy.run_path(str(resolver))["installed_release"]


def refresh_release():
    global RELEASE, release_ref, release
    next_path = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
    selection = installed_release(ops, baseline_release_ref, (next_path,))
    if selection is None:
        raise WaitForWindow("Standing cadence has no known qualified release")
    RELEASE, release_ref, release = selection


def check_window():
    cadence = props(ops["CADENCE"], CADENCE_FIELDS)
    if cadence["ActiveState"] != "inactive" or cadence["Job"] or cadence["Result"] != "success":
        raise WaitForWindow("Standing cadence is active or has no accepted completion")
    assert release["binding"]["path"] + " run" in cadence["ExecStart"]
    assert props(ops["TIMER"], "ActiveState,InvocationID") == {"ActiveState":"active","InvocationID":ops["TIMER_IID"]}
    tick = run("busctl","get-property","org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer","NextElapseUSecMonotonic")
    if int(tick.split()[1]) / 1e6 - time.monotonic() <= RUNTIME + 65:
        raise WaitForWindow("Next standing observation is too close for this bounded verifier")
    return cadence


def check_drain(terminal):
    for name in (producer, watcher):
        if props(name, ",".join(DRAINED)) != DRAINED:
            raise WaitForWindow(f"{name} is still draining")
        assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
    guard_fields = {**DRAINED, "InvocationID":"", "Result":"", "ExecMainStatus":""}
    observed = props(guard, ",".join(guard_fields))
    assert observed == {key:terminal["guard"][key] for key in guard_fields}
    assert observed["ActiveState"] in ("inactive","failed")
    assert all(observed[key] == DRAINED[key] for key in DRAINED if key != "ActiveState")
    assert not (Path("/sys/fs/cgroup/system.slice") / guard).exists()
    assert props(timer,"ActiveState,Job") == {"ActiveState":"inactive","Job":""}


def admit():
    refresh_release()
    terminal_ref = ref(terminal_path)
    terminal = actor["terminal_receipt"](shared, terminal_ref, preparation["registration"])
    check_drain(terminal)
    shared["journal_success"](producer, actor["INVOCATION"])
    shared["journal_success"](watcher, actor["WATCHER_INVOCATION"])
    cadence = check_window()
    git = ("runuser", "-u", "ubuntu", "--", "git", "-C", "/home/ubuntu/.jetstreamer-private/epoch230-99625903-controls-v1")
    run(*git, "fetch", "origin", "account-updates", timeout=30)
    fresh_prep, fresh_inputs, reader = actor["static_inputs"](shared)
    assert fresh_prep == prep and fresh_inputs == preparation
    request = BASE / f"horizon262-foundation-roster-230-99625903-retained-verify-{time.time_ns()}"
    command = [release["roster"]["path"], str(request), "--active-census"]
    census = subprocess.run(command, capture_output=True, text=True, timeout=80)
    if census.returncode:
        diagnostic = census.stderr.strip()
        if any(gate in diagnostic for gate in ("cadence lock is busy", "stale/future evidence", "changed across")):
            raise WaitForWindow(diagnostic)
        census.check_returncode()
    quote = json.loads(census.stdout)
    assert quote == ref(request / "roster.json")
    roster = bound(quote)
    capacity = roster["capacity"]
    if not capacity["fits"]:
        raise WaitForWindow(f"Fresh native roster does not fit: {quote}")
    assert not roster["admission_issued"] and not roster["publication_authorized"]
    if capacity["protected_226_suffix_state"] != "verified-closed":
        assert capacity["protected_226_suffix_state"] == "outside-quote"
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim","active_suffix_226_registration",
            "active_assembly_226_registration","active_verification_226_launch","active_holding_226_launch"))
        fleet = bound(roster["fleet"], sealed=False)
        assert (fleet["first_epoch"],fleet["last_epoch"]) == (201,300)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise WaitForWindow("Standing cadence lock is busy") from None
        if check_window() != cadence or not 0 <= time.time() - roster["recorded_unix_seconds"] <= 90:
            raise WaitForWindow("Standing cadence changed since the roster quote")
        assert ref(RELEASE) == release_ref
        owners = {name: props(name, FIELDS) for name in roster["owners"]}
        assert all(owner == {key:roster["owners"][name]["systemd"][key] for key in owner} for name,owner in owners.items())
        guards = {}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"],"ActiveState,InvocationID,Unit") == {
                "ActiveState":"active","InvocationID":row["timer_invocation_id"],"Unit":row["unit"]}
            guards[row["unit"]] = props(row["unit"],"AllowedCPUs")
        live = {line.split()[0] for line in run("systemctl","list-units","--type=service","--state=running,activating",
            "--plain","--no-pager","--no-legend").splitlines()
            if line.startswith(("epoch","qa-","horizon-","foundation-","archive-","jetstreamer-","gent-foundation"))}
        selector = "qa-foundation-296-restored-prefix-selection-v2.service"
        compiler = "qa-foundation-231-99934488-retained-linked-controls-v2.service"
        try:
            support = ops["supplemental"](live-{selector, compiler}, owners, guards)
        except AssertionError as error:
            if error.args and isinstance(error.args[0], str) and error.args[0] in live - owners.keys() - guards.keys():
                raise WaitForWindow(f"Unclassified support owner {error.args[0]}") from None
            raise
        if compiler in live - owners.keys():
            compiler_state = BASE / "horizon231-99934488-retained-linked-controls-v2"
            if not (compiler_state / "launch.json").is_file():
                raise WaitForWindow("Epoch 231 linked compiler launch receipt is being committed")
            reference = ref(compiler_state / "launch.json")
            launched = bound(reference)
            terms = bound(launched["admission"])
            observed = props(compiler, FIELDS)
            if observed != launched["actor"]:
                raise WaitForWindow("Epoch 231 linked compiler changed during the quote")
            assert terms["schema"] == "foundation-epoch231-99934488-retained-linked-controls-build-admission-v1"
            assert terms["cpus"] == [28, 29] and terms["memory_bytes"] == 28 << 30
            assert terms["home_bytes"] == 512 << 20 and terms["publication_authorized"] is False
            assert (observed["AllowedCPUs"], observed["MemoryMax"], observed["MemorySwapMax"]) == ("28-29", str(28 << 30), "0")
            support[compiler] = {"owner": observed, "disk_bytes": terms["home_bytes"], "receipt": reference}
        if selector in live - owners.keys():
            selector_ref = ref(BASE/"horizon296-virtual-assembly-inputs-v1/prefix-selection-run-v2/launch.json")
            selector_launch = bound(selector_ref)
            terms = bound(selector_launch["admission"])
            scanning = props(selector, FIELDS)
            if scanning != selector_launch["owner"]:
                raise WaitForWindow("epoch 296 selector owner changed during verification admission")
            assert terms["schema"] == "foundation-epoch296-restored-prefix-selection-admission-v1"
            assert terms["cpus"] == [30,31] and terms["ram_bytes"] == 8<<30 and terms["disk_bytes"] == 64<<20
            assert scanning["AllowedCPUs"] == "30-31" and scanning["MemorySwapMax"] == "0"
            assert scanning["MemoryMax"] == str(terms["ram_bytes"])
            support[selector] = {"owner":scanning,"disk_bytes":terms["disk_bytes"],"receipt":selector_ref}

        if any(not ops["cpus"](row["AllowedCPUs"]).isdisjoint(PHYSICAL)
               for row in (*owners.values(),*guards.values(),*(item["owner"] for item in support.values()))):
            raise WaitForWindow("Verifier physical CPUs are occupied in the native roster")
        for cpu in CPUS:
            siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text().strip()
            assert ops["cpus"](siblings) == {cpu, cpu+64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                if len(mask) != os.cpu_count() and not mask.isdisjoint(PHYSICAL) and (task/"cmdline").read_bytes():
                    raise WaitForWindow(f"Verifier physical CPUs have an affine task at {task}")
            except (FileNotFoundError, ProcessLookupError):
                continue
        extra_disk = sum(row["disk_bytes"] for row in support.values())
        extra_ram = sum(int(row["owner"]["MemoryMax"]) for row in support.values())
        fs = os.statvfs(STATE)
        margins = {"home":min(capacity["available_disk_bytes"],fs.f_bavail*fs.f_frsize)-capacity["required_disk_bytes"]-DISK-extra_disk,
            "hard_ram":capacity["host_total_memory_bytes"]-capacity["required_hard_memory_bytes"]-RAM-extra_ram,
            "available_ram":capacity["available_memory_bytes"]-capacity["required_remaining_memory_bytes"]-RAM-extra_ram}
        assert STATE.stat().st_dev == roster["filesystem_device"]
        if min(margins.values()) < 0:
            raise WaitForWindow(f"Verifier does not fit protected resources: {margins}")
        check_drain(terminal)
        assert ref(terminal_path) == terminal_ref and ref(prep["path"]) == prep
        assert not RUN.exists()
        assert props(unit,"ActiveState,LoadState,Job") == {"ActiveState":"inactive","LoadState":"not-found","Job":""}
        RUN.mkdir(mode=0o700)
        admission = seal(RUN/"admission.json", {"schema":actor["ADMISSION"],"actor":ref(ACTOR),"preparation":prep,
            "terminal":terminal_ref,"reader_proof":reader,"account_updates":reader["branch"],"release":release_ref,
            "census":quote,"support":support,"margins":margins,"cpus":sorted(CPUS),"excluded_cores":sorted(PHYSICAL-CPUS),
            "disk_margin_bytes":margins["home"],"ram_bytes":RAM,"disk_bytes":DISK,"runtime_seconds":RUNTIME,
            "publication_authorized":False})
        options = ("AllowedCPUs=32-35","CPUAffinity=32-35","MemoryMax=8G","MemorySwapMax=0",f"RuntimeMaxSec={RUNTIME}",
            "TasksMax=40","NoNewPrivileges=yes","PrivateNetwork=yes","ProtectSystem=strict","ProtectHome=read-only",
            f"ReadWritePaths={RUN}","TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777","UMask=0077","Restart=no","OOMPolicy=kill")
        run("systemd-run","--quiet","--service-type=exec","--unit="+unit,*("--property="+item for item in options),
            "/usr/bin/python3","-IB",str(ACTOR),"--verify")
        owner = props(unit,FIELDS)
        assert (owner["ActiveState"],owner["AllowedCPUs"],owner["MemoryMax"],owner["MemorySwapMax"]) == ("active","32-35",str(RAM),"0")
        assert int(owner["MainPID"]) > 1
        launch = seal(RUN/"launch.json", {"admission":admission,"owner":owner,"publication_authorized":False})
        print(json.dumps(launch),flush=True)
        return launch,owner["InvocationID"]


if sys.argv[1:] == ["--check-static"]:
    refresh_release()
    print(json.dumps({"preparation":prep,"release":release_ref,"verification_admitted":False}))
    raise SystemExit(0)
assert sys.argv[1:] == ["--await"]
descriptor = (KIT / "verify-transition-v4.lock").open("a")
fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
print(json.dumps({"awaiting":terminal_path.as_posix(),"producer_invocation":actor["INVOCATION"],"preparation":prep}),flush=True)
deadline = time.monotonic() + 7 * 3600
while not terminal_path.is_file():
    observed = props(watcher,"ActiveState,InvocationID")
    if observed != {"ActiveState":"active","InvocationID":actor["WATCHER_INVOCATION"]} and not terminal_path.is_file():
        raise RuntimeError("Exact terminal watcher exited before sealing a result")
    assert time.monotonic() < deadline
    time.sleep(12)
terminal = bound(ref(terminal_path))
assert terminal["invocation_id"] == actor["INVOCATION"] and terminal["launch"] == preparation["registration"]
if terminal["failure"] is not None or terminal["state"] != "checkpoint-verified":
    print(json.dumps({"terminal":ref(terminal_path),"state":terminal["state"],"failure":terminal["failure"],"verification_admitted":False}))
    raise SystemExit(4)
while True:
    try:
        launch, invocation = admit()
        break
    except WaitForWindow as error:
        print(str(error),flush=True)
        assert time.monotonic() < deadline
        time.sleep(20)
deadline = time.monotonic() + RUNTIME + 20
while props(unit,"ActiveState")["ActiveState"] in ("active","activating","deactivating"):
    assert time.monotonic() < deadline
    time.sleep(4)
_,cursor = ops["closed"](unit,invocation)
completion = ref(RUN/"completion.json")
receipt = bound(completion)
assert receipt["verifier_invocation"] == invocation and receipt["full_poh_verified"] and not receipt["publication_authorized"]
print(json.dumps(seal(RUN/"verified-drain.json", {"launch":launch,"completion":completion,"pid1_success_cursor":cursor,
    "publication_authorized":False})),flush=True)
