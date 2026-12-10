"""Guard the successor epoch 264 zero-entry bootstrap freeze after admission."""

import datetime
import hashlib
import fcntl
import subprocess
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import sys
import tempfile
import time

BASE = Path("/var/lib/jetstreamer")
RAM, GUARD_RAM = 144 << 30, 1 << 30
CAP, EVIDENCE = 96 << 30, 64 << 20
TIMEOUT = 900
KIT = BASE / "horizon264-114135306-frozen-bank-dec10-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114135306-frozen-bank-dec10-v1")
UNIT = "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service"
CPUS, MASK, GUARD_CPU = set(range(42, 46)), "42-45", 46
BIND_FIELDS = ("device", "inode", "size", "ctime_ns", "mtime_ns")


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def identity(path):
    info = Path(path).lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    return dict(device=info.st_dev, inode=info.st_ino, size=info.st_size,
                ctime_ns=info.st_ctime_ns, mtime_ns=info.st_mtime_ns)


def bound(binding):
    assert sha(binding["path"]) == binding["sha256"]
    return read(binding["path"])


def load_scope(path, digest):
    assert sha(path) == digest
    scope = read(path)
    assert scope["schema"] == "foundation-historical-bootstrap-bank-scope-v1"
    assert scope["publication_authorized"] is False and scope["replay_authorized"] is False
    assert scope["threads"] == len(CPUS)
    assert Path(scope["root"]) == ROOT and scope["unit"] == UNIT
    assert Path(path) == KIT / "scope.json"
    return scope


def worker(path, digest):
    scope = load_scope(path, digest)
    assert os.getuid() == 1000 and os.sched_getaffinity(0) == CPUS
    state, root = Path(path).parent, Path(scope["root"])
    layout = runpy.run_path(scope["mount_helper"]["path"])
    mounts = layout["mounts"](Path("/proc/self"))
    assert layout["covering"](mounts, root)["fstype"] == "ext4"
    for binding in scope["bindings"]:
        destination = Path(binding["destination"])
        assert identity(destination) == {k: binding[k] for k in BIND_FIELDS}
        assert "ro" in mounts[destination]["mode"] and "rw" not in mounts[destination]["mode"]
    assert sha(scope["worker"]) == scope["worker_sha256"]
    assert sha(scope["probe"]["path"]) == scope["probe"]["sha256"]
    ready = dict(invocation_id=os.environ["INVOCATION_ID"], pid=os.getpid(), scope_sha256=digest)
    with (root / "ready.json").open("x") as stream:
        json.dump(ready, stream)
        stream.flush()
        os.fsync(stream.fileno())
    deadline = time.monotonic() + 40
    while not (state / "release.json").is_file():
        assert time.monotonic() < deadline, "invocation-bound guard release absent"
        time.sleep(0.25)
    release = read(state / "release.json")
    assert release["ready"] == ready
    os.execv(scope["probe"]["path"], [scope["probe"]["path"], path])


def ref(path):
    path = Path(path)
    assert path.is_file()
    return {"path": str(path), "sha256": sha(path)}


def runner(*args, timeout=30):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def props(unit, fields):
    return dict(line.split("=", 1) for line in runner(
        "/usr/bin/systemctl", "show", unit, "-p", fields).splitlines())


def publish(path, value, owner=0):
    path = Path(path)
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as f:
            os.fchown(f.fileno(), 0, owner)
            os.fchmod(f.fileno(), 0o440 if owner else 0o400)
            json.dump(value, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.link(temp, path)
    finally:
        os.unlink(temp)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)


def wait_for(sample, deadline, message):
    while time.monotonic() < deadline:
        result = sample()
        if result:
            return result
        time.sleep(0.25)
    raise RuntimeError(message)


OWNER = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"



def mask(value):
    out=set()
    for item in value.strip().replace(" ",",").split(","):
        if item:
            left,_,right=item.partition("-");out.update(range(int(left),int(right or left)+1))
    return out


def command(*cmd):
    return runner(*cmd, timeout=100)


def live_props(name, keys):
    return props(name, ",".join(keys))


def live(census,kit,cpu,ram,disk):
    assert census["schema"]=="foundation-active-capacity-census-v1"
    assert 0<=time.time()-census["recorded_unix_seconds"]<90
    cap=census["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"]=="verified-closed"
    assert census["filesystem_device"]==kit.stat().st_dev
    reserved=set().union(*(mask(Path(f"/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list").read_text()) for i in cpu))
    assert reserved==cpu|{i+64 for i in cpu}
    guards=set()
    for g in census["periodic_guards"].values():
        assert live_props(g["timer"],["ActiveState","InvocationID","Unit"])==dict(ActiveState="active",InvocationID=g["timer_invocation_id"],Unit=g["unit"])
        assert reserved.isdisjoint(mask(live_props(g["unit"],["AllowedCPUs"])["AllowedCPUs"]))
        guards.add(g["unit"])
    services=command("systemctl","list-units","--type=service","--state=running,activating","--no-legend","--plain","--no-pager")
    prefixes=("horizon-","foundation-","qa-","jetstreamer-","archive-","epoch","checkpoint-","gent-foundation")
    running={l.split()[0] for l in services.splitlines() if l.startswith(prefixes)}
    helper = BASE/"horizon266-115139016-source-handoff-build-dec10-v2/auxiliary.py"
    assert ref(helper)["sha256"] == "4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c"
    held = runpy.run_path(str(helper))["receivers"]()
    direct_helper = BASE/"horizon266-115139016-source-handoff-build-dec10-v2/prepare-230.py"
    assert ref(direct_helper)["sha256"] == "3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609"
    get_direct = runpy.run_path(str(direct_helper))["direct_266_owners"]
    direct = get_direct()
    for name, row in direct.items():
        assert name not in held
        held[name] = {"active": True, "application_ram_bytes":row["ram"], **row}
    direct_disk = sum(row["disk"] for name,row in direct.items() if name not in census["owners"])
    aux = {name for name, info in held.items() if info["active"]}
    aux_charge = sum(row["application_ram_bytes"] for name,row in held.items()
                     if not row["active"] or name not in census["owners"])
    assert running-guards == set(census["owners"]) | aux, (running-guards, set(census["owners"]), aux)
    aux_envelopes = {name: live_props(name, ["ActiveState", "MainPID", "InvocationID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"]) for name in aux}
    for row in aux_envelopes.values():
        assert reserved.isdisjoint(mask(row["AllowedCPUs"]))
    keys=["ActiveState","MainPID","InvocationID","AllowedCPUs","MemoryMax","ControlGroup","MemorySwapMax"]
    for name,saved in census["owners"].items():
        actual=live_props(name,keys)
        assert actual=={key:saved["systemd"][key] for key in keys} and actual["ActiveState"]=="active",name
        assert reserved.isdisjoint(mask(actual["AllowedCPUs"])),name
    for p in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            pinned=os.sched_getaffinity(int(p.name))
            assert len(pinned)==os.cpu_count() or reserved.isdisjoint(pinned) or not (p/"cmdline").read_bytes(),p
        except (FileNotFoundError,ProcessLookupError):
            continue
    fs=os.statvfs(kit);mem=int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))*1024
    margins=dict(disk=min(fs.f_bavail*fs.f_frsize,cap["available_disk_bytes"])-cap["required_disk_bytes"]-disk-direct_disk,
                 hard_ram=cap["host_total_memory_bytes"]-cap["required_hard_memory_bytes"]-ram-aux_charge,
                 available_ram=min(mem,cap["available_memory_bytes"])-cap["required_remaining_memory_bytes"]-ram-aux_charge)
    assert min(margins.values())>=0,margins
    assert runpy.run_path(str(helper))['receivers']() == {n: i for n,i in held.items() if n not in direct}
    assert get_direct()==direct
    for name,saved in aux_envelopes.items():
        assert live_props(name,list(saved))==saved,name
    return dict(margins=margins,owners=sorted(census["owners"]),guards=sorted(guards),cpus=sorted(cpu),siblings=sorted(reserved-cpu),
                ram_bytes=ram,persistent_bytes=disk,auxiliary=aux_envelopes,held_mounts=held,held_and_auxiliary_ram_bytes=aux_charge,extra_266_disk=direct_disk)


def fit_candidate(scope, native_ref):
    roster = bound(native_ref)
    home = Path(scope["root"]).parent
    held_fit = live(roster, home, CPUS | {GUARD_CPU}, RAM + GUARD_RAM, CAP + EVIDENCE)
    protected = roster["capacity"]["required_disk_bytes"] + EVIDENCE + held_fit["extra_266_disk"]
    return {"census": native_ref, "cpu_mask": MASK, "guard_cpu": GUARD_CPU,
            "margins": held_fit["margins"], "minimum_free_bytes": protected,
            "worker_ram": RAM, "guard_ram": GUARD_RAM, "whole_tree_cap": CAP,
            "held_ram_fit": held_fit}



def run(path, digest):
    os.umask(0o077)
    assert os.geteuid() == 0
    scope = load_scope(path, digest)
    state, root = Path(path).parent, Path(scope["root"])
    assert sha(__file__)==scope["actor"]["sha256"]
    preparer = scope["scope_preparer"]
    assert Path(preparer["path"]) == KIT / "prepare_scope.py"
    assert ref(preparer["path"]) == preparer
    preparation = runpy.run_path(preparer["path"])
    rebuilt = preparation["deployment_scope"](scope["accepted_observation"])
    assert rebuilt == scope, "scope differs from held successor, predecessor closure or enrolled deployment"
    for binding in scope["bindings"]:
        assert identity(binding["path"])=={key:binding[key] for key in BIND_FIELDS}
    assert sha(scope["probe"]["path"])==scope["probe"]["sha256"]
    assert sha(scope["mount_helper"]["path"])==scope["mount_helper"]["sha256"]
    assert sha(scope["worker_source"])==scope["worker_sha256"]
    assert sha(scope["guard"]["path"])==scope["guard"]["sha256"]
    roster = bound(scope["native_release"])["roster"]
    assert ref(roster["path"]) == roster
    census_root = BASE / f"horizon262-foundation-roster-264-successor-bank-{time.time_ns()}"
    native_ref = json.loads(runner(roster["path"], str(census_root), "--active-census-ready-226", timeout=120))
    assert native_ref == ref(census_root / "roster.json")
    worker_cpus, mask, guard_cpu = CPUS, MASK, GUARD_CPU
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        completed = bound(scope["accepted_observation"])
        observation = bound(completed["observer"])
        bound(completed["fleet"])
        sample = datetime.datetime.fromisoformat(observation["recorded_at_utc"].replace("Z", "+00:00"))
        age = time.time() - sample.timestamp()
        assert 0 <= age < 1800 - TIMEOUT - 150, "require the next accepted cut or native enrollment"
        fit = fit_candidate(scope, native_ref)
        unit, guard_name = scope["unit"], scope["unit"].removesuffix(".service") + "-guard"
        assert not root.exists()
        for name in (unit, guard_name + ".service", guard_name + ".timer"):
            assert props(name, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        root.mkdir(mode=0o700)
        os.chown(root, 1000, 1000)
        for leaf in ("ledger", "scratch", "input"):
            item = root / leaf
            item.mkdir(mode=0o700)
            os.chown(item, 1000, 1000)
        for binding in scope["bindings"]:
            Path(binding["destination"]).touch(exist_ok=False, mode=0o400)
        executable = root / "historical-worker"
        assert scope["worker"] == str(executable)
        with Path(scope["worker_source"]).open("rb") as source, executable.open("xb") as target:
            shutil.copyfileobj(source, target)
            os.fchmod(target.fileno(), 0o555)
            target.flush()
            os.fsync(target.fileno())
        assert sha(executable) == scope["worker_sha256"]
        guard_dir = state / "guard"
        guard_dir.mkdir(mode=0o700)
        stdout, stderr = state / "probe.stdout", state / "probe.stderr"
        for file in (stdout, stderr):
            file.touch(exist_ok=False, mode=0o600)
        settings = (
            "User=1000", "Group=1000", f"AllowedCPUs={mask}", f"CPUAffinity={mask}",
            f"MemoryMax={RAM}", "MemorySwapMax=0", "TasksMax=256", f"RuntimeMaxSec={TIMEOUT}",
            "Type=exec", "RemainAfterExit=yes", "KillMode=control-group", "OOMPolicy=kill",
            "PrivateNetwork=yes", "PrivateTmp=yes", "NoNewPrivileges=yes", "ProtectSystem=strict",
            "ProtectHome=read-only", f"ReadWritePaths={root}", f"ReadOnlyPaths=/tmp /var/tmp {executable}",
            "BindReadOnlyPaths=" + " ".join(f"{row['path']}:{row['destination']}" for row in scope["bindings"]),
            f"StandardOutput=append:{stdout}", f"StandardError=append:{stderr}", "UMask=0077", "Restart=no",
        )
        admit = publish(state / "admission.json",
                        dict(fit=fit, scope=ref(path), source_revision=scope["source_revision"], publication_authorized=False))
        started, armed = False, False
        owner_invocation = None
        try:
            runner("systemd-run", "--quiet", f"--unit={unit}", *(f"--property={item}" for item in settings),
                   "/usr/bin/python3", "-IB", __file__, "worker", path, digest, timeout=20)
            started = True
            ready_path = root / "ready.json"
            ready = wait_for(lambda: read(ready_path) if ready_path.is_file() and ready_path.stat().st_size else None,
                                      time.monotonic() + 15, "restore namespace did not bind its inputs")
            owner = props(unit, OWNER)
            owner_invocation = owner["InvocationID"]
            cgroup = f"/system.slice/{unit}"
            assert owner == dict(Id=unit, ActiveState="active", InvocationID=ready["invocation_id"],
                                 MainPID=str(ready["pid"]), ControlGroup=cgroup, AllowedCPUs=mask,
                                 MemoryMax=str(RAM), MemorySwapMax="0")
            assert Path(f"/proc/{ready['pid']}/cgroup").read_text().strip() == f"0::{cgroup}"
            assert os.sched_getaffinity(ready["pid"]) == worker_cpus
            guard = scope["guard"]
            assert sha(guard["path"]) == guard["sha256"]
            plan = publish(state / "guard-plan.json", {
                "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": unit,
                "invocation_id": owner["InvocationID"], "filesystem": "/home/ubuntu",
                "minimum_free_bytes": fit["minimum_free_bytes"], "worker_root": str(root),
                "maximum_root_physical_bytes": CAP, "maximum_worker_vmas": 3_500_000,
                "receipt_directory": str(guard_dir),
            })
            command = (guard["path"], plan["path"], "--plan-sha256", plan["sha256"], "--self-sha256", guard["sha256"])
            runner(*command, "--validate-plan-only", timeout=10)
            runner("systemd-run", "--quiet", f"--unit={guard_name}", "--on-active=150ms",
                   "--on-unit-inactive=5s", "--timer-property=AccuracySec=100ms",
                   "--timer-property=RemainAfterElapse=no", "--property=Type=oneshot",
                   "--property=StartLimitIntervalSec=0", f"--property=AllowedCPUs={guard_cpu}",
                   f"--property=CPUAffinity={guard_cpu}", f"--property=MemoryMax={GUARD_RAM}",
                   "--property=MemorySwapMax=0", "--property=TimeoutStartSec=20s", *command, timeout=15)
            armed = True
            def approved_sample():
                for sample_path in sorted(guard_dir.glob("sample-*.json")):
                    sample = read(sample_path)
                    if (sample["producer_invocation_id"] == owner["InvocationID"]
                            and sample["plan_sha256"] == plan["sha256"] and sample["guard_sha256"] == guard["sha256"]):
                        assert sample["trip_reason"] is None and sample["producer_stop_enabled"]
                        assert sample["available_bytes"] >= fit["minimum_free_bytes"]
                        assert not sample["root_physical_observation"]["exceeds_budget"]
                        return ref(sample_path)
            sample = wait_for(approved_sample, time.monotonic() + 25, "no live bound guard sample")
            timer = props(guard_name + ".timer", "ActiveState,InvocationID,Unit")
            assert timer["ActiveState"] == "active" and timer["Unit"] == guard_name + ".service"
            launch = publish(state / "launch.json", dict(owner=owner, guard_timer=timer,
                             guard=sample, admission=admit, publication_authorized=False))
            publish(state / "release.json", dict(ready=ready, launch=launch), owner=1000)
            fcntl.flock(lock, fcntl.LOCK_UN)
            print(json.dumps(launch), flush=True)
            deadline = time.monotonic() + TIMEOUT
            while True:
                status = props(unit, "SubState,ExecMainStatus,Result,MainPID,InvocationID")
                if status["SubState"] in ("exited", "failed", "dead"):
                    break
                assert time.monotonic() < deadline
                time.sleep(5)
            assert status == dict(SubState="exited", ExecMainStatus="0", Result="success",
                                  MainPID="0", InvocationID=owner["InvocationID"]), status
            result = read(stdout)
            assert result["invocation_id"] == owner["InvocationID"]
            assert result["replay_entries_processed"] == 0 and result["publication_authorized"] is False
            validator = scope["check_bank_output"]
            assert ref(validator["path"]) == validator
            verify = runpy.run_path(validator["path"])
            comparison = verify["compare"](result, scope, bound(scope["protected_inputs"]["prior_bank"])["result"], owner["InvocationID"])
        finally:
            if started:
                current = props(unit, "LoadState,ActiveState,MainPID,ControlGroup,Job,InvocationID")
                if current["LoadState"] != "not-found":
                    if owner_invocation is not None:
                        assert current["InvocationID"] == owner_invocation, "producer ownership changed"
                    runner("systemctl", "stop", unit, timeout=30)
                assert props(unit, "MainPID,ControlGroup,Job") == {"MainPID": "0", "ControlGroup": "", "Job": ""}
                assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
            if armed:
                timer_unit = guard_name + ".timer"
                guard_unit = guard_name + ".service"
                runner("systemctl", "stop", timer_unit, timeout=30)
                if props(guard_unit, "ActiveState")["ActiveState"] not in ("inactive", "failed"):
                    runner("systemctl", "stop", guard_unit, timeout=30)
                assert props(timer_unit, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
        for name in (unit, guard_name + ".service"):
            assert props(name, "MainPID,ControlGroup,Job") == {"MainPID": "0", "ControlGroup": "", "Job": ""}
            assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
        assert not list(Path(scope["scratch"]).iterdir()), "restore scratch still holds worker state"
        events = [json.loads(line) for line in runner("journalctl", "--no-pager", "-o", "json",
                  "_PID=1", f"UNIT={unit}", f"INVOCATION_ID={owner['InvocationID']}").splitlines() if line]
        success = [event for event in events if event.get("MESSAGE", "").endswith("Deactivated successfully.")]
        assert len(success) == 1, "producer PID 1 success was not observed"
        usage = next((event for event in events if "MEMORY_PEAK" in event), {})
        samples = [read(p) for p in guard_dir.glob("sample-*.json")]
        assert samples and all(item["producer_invocation_id"] == owner["InvocationID"] and
                               item["plan_sha256"] == plan["sha256"] and item["guard_sha256"] == guard["sha256"]
                               and item["trip_reason"] is None for item in samples)
        assert not any(p == str(root) or p.startswith(str(root) + "/")
                       for p in (line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()))
        for file in (stdout, stderr):
            file.chmod(0o400)
        print(json.dumps(publish(state / "verified-drain.json", dict(
            result=result, cursor_comparison=comparison, launch=launch, stdout=ref(stdout), stderr=ref(stderr), scope=ref(path),
            pid1_success_cursor=success[0]["__CURSOR"], guard_samples=len(samples),
            memory_peak_bytes=int(usage["MEMORY_PEAK"]) if usage else None,
            maximum_observed_tree_bytes=max((item.get("root_physical_observation") or {}).get("conservative_physical_bytes", 0)
                                            for item in samples),
            publication_authorized=False, producer_drained=True, guard_drained=True))), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Python assertions must be enabled")
    if sys.argv[1] == "worker":
        worker(*sys.argv[2:])
    elif sys.argv[1] == "run":
        run(*sys.argv[2:])
    else:
        raise SystemExit("expected run or worker")
