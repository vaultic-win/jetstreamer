"""Admit an isolated, guarded historical snapshot restore before the next fleet observation."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import sys
import time

BASE = Path("/var/lib/jetstreamer")
FIT = BASE / "horizon266-115121901-stock-workerless-v1/probe.py"
FIT_HASH = "a9cdcc160729466dd75092cdb7aa1e3def4b94b002756e09b87be6133de3b354"
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_HASH = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
RAM, GUARD_RAM = 144 << 30, 1 << 30
CAP, EVIDENCE = 464 << 30, 64 << 20
TIMEOUT = 900
DEFAULT_PLACEMENT = (set(range(32, 38)), "32-37", 38)
EPOCH264_UNIT = "horizon-qualify-264-114114098-bootstrap-bank-v1.service"
EPOCH264_FIXTURE = BASE / "horizon264-114114098-standalone-fixture-v1/verified-drain.json"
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


def placement(scope):
    if scope["unit"] == EPOCH264_UNIT:
        assert scope["reference"]["slot"] == 114_086_812
        assert Path(scope["workerless"]["path"]) == EPOCH264_FIXTURE
        return {46, 47}, "46-47", 45
    return DEFAULT_PLACEMENT


def load_scope(path, digest):
    assert sha(path) == digest
    scope = read(path)
    assert scope["schema"] == "foundation-historical-bootstrap-bank-scope-v1"
    assert scope["publication_authorized"] is False and scope["replay_authorized"] is False
    assert scope["threads"] == len(placement(scope)[0])
    return scope


def worker(path, digest):
    scope = load_scope(path, digest)
    assert os.getuid() == 1000 and os.sched_getaffinity(0) == placement(scope)[0]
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


def fresh_fit(common, support, supplemental, scope):
    props, ref, runner = (common[key] for key in ("props", "reference", "run"))
    cadence = common["CADENCE"]
    before = props(cadence, common["CADENCE_FIELDS"])
    assert (before["ActiveState"], before["Job"], before["Result"]) == ("inactive", "", "success")
    assert common["time_to_cadence"]() > TIMEOUT + 150
    install, release, deployment = common["live_release"](before)
    output = BASE / f"horizon262-foundation-roster-bootstrap-probe-{time.time_ns()}"
    native_ref = json.loads(runner(deployment["roster"]["path"], str(output),
                                   "--active-census-ready-226", timeout=65))
    assert native_ref == ref(output / "roster.json")
    roster = bound(native_ref)
    assert props(cadence, common["CADENCE_FIELDS"]) == before
    assert ref(install["path"]) == install and ref(release["path"]) == release
    extra = supplemental(common, support["running"]().keys() - roster["owners"].keys())
    owners, guards, proofs, extra_disk, extra_ram = support["live_scope"](roster, extra)
    worker_cpus, mask, guard_cpu = placement(scope)
    reserved = worker_cpus | {guard_cpu}
    excluded = reserved | {cpu + 64 for cpu in reserved}
    cpus = support["cpus"]
    for cpu in reserved:
        siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert cpus(siblings.read_text()) == {cpu, cpu + 64}
    for name, owner in owners.items():
        assert owner["AllowedCPUs"] and not cpus(owner["AllowedCPUs"]) & excluded, name
    for guard in guards:
        assert not cpus(props(guard, "AllowedCPUs")["AllowedCPUs"]) & excluded, guard
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            assert len(affinity) == os.cpu_count() or not affinity & excluded or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    cap = roster["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    root_parent = Path(scope["root"]).parent
    assert root_parent.stat().st_dev == roster["filesystem_device"] == 66305
    fs = os.statvfs(root_parent)
    available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
    floor = cap["required_disk_bytes"] + extra_disk + EVIDENCE
    ram = extra_ram + RAM + GUARD_RAM
    margins = {
        "disk": min(fs.f_bavail * fs.f_frsize, cap["available_disk_bytes"]) - floor - CAP,
        "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - ram,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - ram,
    }
    assert min(margins.values()) >= 0, margins
    support["assert_same_running"](owners, roster)
    return dict(census=native_ref, release=release, supplemental=proofs, margins=margins,
                minimum_free_bytes=floor, expected_cpu_mask=mask, guard_cpu=guard_cpu,
                worker_ram=RAM, guard_ram=GUARD_RAM, whole_tree_cap=CAP, publication_authorized=False)


def run(path, digest, revision):
    assert os.geteuid() == 0 and sha(COMMON) == COMMON_HASH and sha(FIT) == FIT_HASH
    scope = load_scope(path, digest)
    state, root = Path(path).parent, Path(scope["root"])
    common = runpy.run_path(str(COMMON))
    tools = runpy.run_path(str(FIT))
    props, ref, publish, runner = (common[key] for key in ("props", "reference", "publish", "run"))
    git = common["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    git("merge-base", "--is-ancestor", revision, tip)
    for key in ("actor_source", "probe_source"):
        item = scope[key]
        tracked = git("show", f"{revision}:{item['path']}")
        assert hashlib.sha256(tracked).hexdigest() == item["sha256"]
    assert sha(__file__) == scope["actor_source"]["sha256"]
    assert sha(scope["probe"]["path"]) == scope["probe"]["sha256"]
    namespace = bound(scope["workerless"])
    assert namespace["fixture_drained"] and namespace["namespace_preflight_passed"]
    old = bound(namespace["fixture_scope"])["profile"]
    assert old["worker"] == dict(path=scope["worker_source"], sha256=scope["worker_sha256"])
    assert old["restored_bank_reference"] == scope["reference"]
    assert sha(scope["worker_source"]) == scope["worker_sha256"]
    for binding in scope["bindings"]:
        assert identity(binding["path"]) == {k: binding[k] for k in BIND_FIELDS}
    worker_cpus, mask, guard_cpu = placement(scope)
    support_for = tools["build_support"]
    if scope["unit"] == EPOCH264_UNIT:
        fixture_runner = namespace["runner"]
        assert sha(fixture_runner["path"]) == fixture_runner["sha256"]
        support_for = runpy.run_path(fixture_runner["path"])["build_support"]
    before = props(common["CADENCE"], common["CADENCE_FIELDS"])
    support = common["support_tools"]()
    fit = fresh_fit(common, support, support_for, scope)
    with common["cycle_lock"]():
        assert props(common["CADENCE"], common["CADENCE_FIELDS"]) == before
        assert common["time_to_cadence"]() > TIMEOUT + 100
        roster = bound(fit["census"])
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        _, _, extra, _, _ = support["live_scope"](
            roster, support_for(common, support["running"]().keys() - roster["owners"].keys()))
        assert extra == fit["supplemental"]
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
                        dict(fit=fit, scope=ref(path), source_revision=revision, publication_authorized=False))
        started, armed = False, False
        try:
            runner("systemd-run", "--quiet", f"--unit={unit}", *(f"--property={item}" for item in settings),
                   "/usr/bin/python3", "-IB", __file__, "worker", path, digest, timeout=20)
            started = True
            ready_path = root / "ready.json"
            ready = tools["wait_for"](lambda: read(ready_path) if ready_path.is_file() and ready_path.stat().st_size else None,
                                      time.monotonic() + 15, "restore namespace did not bind its inputs")
            owner = props(unit, common["OWNER"])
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
                        return ref(sample_path, sealed=False)
            sample = tools["wait_for"](approved_sample, time.monotonic() + 25, "no live bound guard sample")
            timer = props(guard_name + ".timer", "ActiveState,InvocationID,Unit")
            assert timer["ActiveState"] == "active" and timer["Unit"] == guard_name + ".service"
            launch = publish(state / "launch.json", dict(owner=owner, guard_timer=timer,
                             guard=sample, admission=admit, publication_authorized=False))
            tools["write_noclobber"](state / "release.json",
                                        tools["json_data"](dict(ready=ready, launch=launch)))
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
        finally:
            if started:
                current = props(unit, "LoadState,ActiveState,MainPID,ControlGroup,Job")
                if current["LoadState"] != "not-found":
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
        for file in (stdout, stderr):
            file.chmod(0o400)
        print(json.dumps(publish(state / "verified-drain.json", dict(
            result=result, launch=launch, stdout=ref(stdout), stderr=ref(stderr),
            publication_authorized=False, producer_drained=True, guard_drained=True))), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        worker(*sys.argv[2:])
    else:
        assert sys.argv[1] == "run"
        run(*sys.argv[2:])
