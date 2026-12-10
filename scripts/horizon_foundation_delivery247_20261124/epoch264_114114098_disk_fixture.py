"""Qualify the held epoch 264 ext4 namespace without starting a historical worker."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon264-114114098-standalone-fixture-v1"
UNIT = "horizon-qualify-264-114114098-ext4-workerless-fixture-v1.service"
GUARD_UNIT = "qa-foundation-264-114114098-ext4-workerless-guard-v1.service"
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_disk_fixture.py"
DRAFT = Path("/home/ubuntu/.jetstreamer-private/epoch264-114114098-seam.Q5c1cZip/draft.json")
SOURCE_TREE = Path("/home/ubuntu/.jetstreamer-private/epoch264-114114098-seam.Q5c1cZip/tree")
DRAFT_SHA = "22f926362157237728fcd6c1499f08bfac386dcca10b0da695886b806720de0e"
COMMON = BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py"
COMMON_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"
BUILD_STATE = BASE / "horizon229-98977565-candidate-worker-build-v1"
BUILD_SUPPORT = {
    "qa-foundation-229-98977565-candidate-worker-build-v1.service": (BUILD_STATE / "launch.json", 64 << 20),
    "qa-foundation-229-98977565-candidate-parent-build-v1.service": (BUILD_STATE / "parent-launch.json", 256 << 20),
}
CPU, GUARD_CPU = 46, 47
RAM, GUARD_RAM = 2 << 30, 1 << 30
HOME_LIMIT = 64 << 20
EVIDENCE = 64 << 20
TIMEOUT = 90
IDENTITY = ("st_dev", "st_ino", "st_size", "st_ctime_ns", "st_mtime_ns")
FIELDS = ("device", "inode", "size", "ctime_ns", "mtime_ns")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_data(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def write_noclobber(path, data, mode=0o440, gid=1000):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        os.fchown(stream.fileno(), os.geteuid(), gid)
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def wait_for(check, deadline, label):
    while time.monotonic() < deadline:
        value = check()
        if value is not None:
            return value
        time.sleep(0.2)
    raise TimeoutError(label)


def fixture_body(document):
    draft, fixture = document["profile"], document["workerless_preflight"]
    root = Path(fixture["fixture"])
    assert root == Path(draft["run_root"] + "-fixture")
    assert root.parent.stat().st_dev == draft["filesystem_device"] == 66305
    assert fixture["schema"] == "foundation-epoch264-114114098-standalone-ext4-preflight-plan-v1"
    assert fixture["preflight_executed"] is fixture["historical_worker_started"] is False
    assert draft["publication_authorized"] is draft["production_admitted"] is False
    assert draft["tmpfs_bytes"] == draft["swap_bytes"] == 0
    assert len(fixture["bindings"]) == len(draft["readonly_bindings"]) == 7
    assert fixture["expected_missing_worker"] == str(root / "worker-intentionally-absent")
    assert fixture["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_7_15"] == fixture["expected_missing_worker"]
    assert fixture["manifest_path"] == str(STATE / "slot-ranges-override.json")
    assert hashlib.sha256(json_data(fixture["manifest"])).hexdigest() == fixture["environment"][
        "JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"]
    for production, test in zip(draft["readonly_bindings"], fixture["bindings"], strict=True):
        assert test["destination"] == str(root / Path(production["destination"]).relative_to(draft["run_root"]))
        assert all(test[k] == production[k] for k in ("path", "sha256", *FIELDS))
    return draft, fixture, root


def verify_inputs(draft, fixture):
    for image in (draft["node"], draft["worker"], draft["checkpoint_names"], draft["ext4_layout_helper"], draft["guard"]):
        assert digest(image["path"]) == image["sha256"], image["path"]
    for binding in fixture["bindings"]:
        src = Path(binding["path"])
        information = src.lstat()
        assert src.resolve() == src and stat.S_ISREG(information.st_mode), src
        assert tuple(getattr(information, key) for key in IDENTITY) == tuple(binding[key] for key in FIELDS)


def probe(scope_path, scope_sha):
    assert os.getuid() == 1000 and os.sched_getaffinity(0) == {CPU}
    assert digest(scope_path) == scope_sha
    envelope = json.loads(scope_path.read_bytes())
    draft, plan, root = fixture_body(envelope)
    layout = runpy.run_path(draft["ext4_layout_helper"]["path"])
    proc = Path("/proc/self")
    mounts = layout["mounts"](proc)
    scratch = root / "scratch"
    work_mount = layout["covering"](mounts, root)
    assert work_mount["fstype"] == "ext4" and "rw" in work_mount["mode"]
    assert layout["covering"](mounts, scratch) == work_mount and scratch not in mounts
    assert scratch.stat().st_dev == root.stat().st_dev == draft["filesystem_device"]
    assert not Path(plan["expected_missing_worker"]).exists()
    assert not list(scratch.iterdir()) and not list((root / "output").iterdir())
    seen = []
    for row in plan["bindings"]:
        destination = Path(row["destination"])
        info = destination.lstat()
        assert stat.S_ISREG(info.st_mode)
        assert tuple(getattr(info, key) for key in IDENTITY) == tuple(row[key] for key in FIELDS)
        assert "ro" in mounts[destination]["mode"] and "rw" not in mounts[destination]["mode"]
        seen.append({"destination": str(destination), "identity": dict(zip(FIELDS, (row[k] for k in FIELDS), strict=True))})
    assert "ro" in mounts[root / "ledger/compact-indexes"]["mode"]
    stamp = {"invocation_id": os.environ["INVOCATION_ID"], "pid": os.getpid(), "scope_sha256": scope_sha,
             "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino, "worker_started": False}
    write_noclobber(root / "receipts/ready.json", json_data(stamp), mode=0o400)
    release_path = STATE / "startup-release.json"
    def read_release():
        return json.loads(release_path.read_bytes()) if release_path.is_file() else None
    release = wait_for(read_release, time.monotonic() + 45, "startup guard release absent")
    assert release["ready"] == stamp and release["fixture_only"] is True
    env = os.environ | plan["environment"]
    assert env["JETSTREAMER_HISTORICAL_WORKER_V1_7_15"] == str(root / "worker-intentionally-absent")
    expected_manifest = env["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"]
    assert digest(Path(plan["manifest_path"])) == expected_manifest
    node = subprocess.run(plan["argv"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          env=env, text=True, timeout=35)
    print(json.dumps({"node_exit": node.returncode, "node_log": node.stdout, "bindings": seen,
                      "scratch_fstype": "ext4", "tmpfs_bytes": 0, "scratch_device": scratch.stat().st_dev,
                      "fixture_invocation": stamp["invocation_id"], "worker_started": False}), flush=True)
    assert node.returncode != 0
    for marker in plan["expected_log_markers"]:
        assert marker in node.stdout, marker
    assert not any((root / "output").iterdir())


def build_support(common, active):
    ref, bound, props = (common[k] for k in ("reference", "bound", "props"))
    supervisor = "qa-229-hourly-98978313-token-trial-controller-v1.service"
    supported = {}
    if supervisor in active:
        path = BASE / "horizon229-98978313-token-trial-fleet-v1/controller-launch.json"
        launch = bound(ref(path))
        fit = bound(launch["fit"])
        assert launch["schema"] == "foundation-epoch229-98978313-token-trial-controller-launch-v1"
        assert fit["schema"] == "foundation-epoch229-98978313-token-trial-controller-fit-v1"
        assert launch["publication_authorized"] is fit["publication_authorized"] is False
        owner = props(supervisor, "Id,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax")
        assert all(value == launch["owner"][key] for key, value in owner.items())
        assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("9", str(2560 << 20), "0")
        supported[supervisor] = (path, "owner", 64 << 20)
    compiler = "qa-foundation-230-99635808-scoped-worker-build-v1.service"
    if compiler in active:
        launch_path = BASE / "horizon230-99635808-scoped-worker-build-v1/launch.json"
        launch_ref = ref(launch_path)
        launch = bound(launch_ref)
        admission = bound(launch["admission"])
        owner = props(compiler, "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax")
        assert launch["owner"] == owner
        assert admission["schema"] == "foundation-epoch230-99635808-scoped-worker-build-admission-v1"
        assert admission["publication_authorized"] is False
        assert admission["cpus"] == [54, 55] and admission["physical_siblings"] == [118, 119]
        assert admission["ram_bytes"] == 24 << 30 and admission["home_bytes"] == 64 << 20
        assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("54-55", str(24 << 30), "0")
        witness = BASE / f"horizon264-114114098-compiler-{owner['InvocationID']}-support-v1.json"
        common["publish"](witness, {"launch": launch_ref, "owner": owner, "publication_authorized": False})
        supported[compiler] = (witness, "owner", admission["home_bytes"])
    return supported

RECOVERY_RELEASE = {
    "path": str(BASE / "horizon230-266-guarded-verification-roster-dec10-v1/native-roster-release.json"),
    "sha256": "be7f57bd56e45bae3076c639183c67b13645404e67836fa6b1b0c32b69a0aa59",
}


def select_recovery():
    global STATE, UNIT, GUARD_UNIT, DRAFT, DRAFT_SHA, SOURCE_TREE
    STATE = BASE / "horizon264-114114098-standalone-fixture-v2"
    UNIT = "horizon-qualify-264-114114098-ext4-workerless-fixture-v2.service"
    GUARD_UNIT = "qa-foundation-264-114114098-ext4-workerless-guard-v2.service"
    DRAFT = BASE / "horizon264-114114098-recovery-preparation-v2/scope.json"
    DRAFT_SHA = "513144a1c95a9a7cfa66c254e7b81aca9727d935746638b5a2e20871db7c984c"
    SOURCE_TREE = Path("/home/ubuntu/.jetstreamer-private/foundation-264-768g-recovery-dec10")


def is_recovery():
    return STATE.name == "horizon264-114114098-standalone-fixture-v2"


def fit(common, fixture):
    props, ref, bound = (common[k] for k in ("props", "reference", "bound"))
    cadence, fields = common["CADENCE"], common["CADENCE_FIELDS"]
    if is_recovery():
        release_ref = RECOVERY_RELEASE
        release = bound(release_ref)
        assert ref(release["roster"]["path"]) == release["roster"]
        assert ref(release["build"]["path"]) == release["build"]
    else:
        before = props(cadence, fields)
        assert (before["ActiveState"], before["Job"], before["Result"]) == ("inactive", "", "success")
        assert common["time_to_cadence"]() > TIMEOUT + 45
        install, release_ref, release = common["live_release"](before)
    folder = BASE / f"horizon262-foundation-roster-264-ext4-fixture-{time.time_ns()}"
    census_ref = json.loads(common["run"](release["roster"]["path"], str(folder), "--active-census-ready-226", timeout=65))
    assert census_ref == ref(folder / "roster.json")
    native = bound(census_ref)
    support = common["support_tools"]()

    if is_recovery():
        assert native["schema"] == "foundation-active-capacity-census-v1"
        other = {}
    else:
        assert props(cadence, fields) == before and common["time_to_cadence"]() > TIMEOUT + 30
        assert ref(install["path"]) == install and ref(release_ref["path"]) == release_ref
        other = build_support(common, support["running"]().keys() - native["owners"].keys())
    owners, guards, supplemental, support_disk, support_ram = support["live_scope"](native, other)
    siblings = {CPU, CPU + 64, GUARD_CPU, GUARD_CPU + 64}
    for cpu in (CPU, GUARD_CPU):
        actual = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
        assert support["cpus"](actual) == {cpu, cpu + 64}
    for who, row in owners.items():
        assert row["AllowedCPUs"] and not support["cpus"](row["AllowedCPUs"]) & siblings, who
    for guard in guards:
        assert not support["cpus"](props(guard, "AllowedCPUs")["AllowedCPUs"]) & siblings, guard
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(task.name))
            assert len(mask) == os.cpu_count() or not mask & siblings or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue
    assert Path(fixture["fixture"]).parent.stat().st_dev == native["filesystem_device"] == 66305
    cap = native["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    filesystem = os.statvfs(Path(fixture["fixture"]).parent)
    free = min(cap["available_disk_bytes"], filesystem.f_bavail * filesystem.f_frsize)
    available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
    floor = cap["required_disk_bytes"] + support_disk + EVIDENCE
    charged = support_ram + RAM + GUARD_RAM
    margins = {
        "home": free - floor - HOME_LIMIT,
        "live_ram": min(available, cap["available_memory_bytes"]) - cap["required_remaining_memory_bytes"] - charged,
        "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - charged,
    }
    assert min(margins.values()) >= 0, margins
    support["assert_same_running"](owners, native)
    return {"census": census_ref, "release": release_ref, "supplemental": supplemental,
            "margins": margins, "guard_floor": floor, "probe_cpu": CPU, "guard_cpu": GUARD_CPU,
            "probe_ram": RAM, "guard_ram": GUARD_RAM, "home_limit": HOME_LIMIT, "production_admitted": False}


def qualify():
    assert os.geteuid() == 0 and digest(DRAFT) == DRAFT_SHA and digest(COMMON) == COMMON_SHA
    common = runpy.run_path(str(COMMON))
    ref, bound, publish, props, run = (common[k] for k in ("reference", "bound", "publish", "props", "run"))
    git = lambda *args: subprocess.check_output(
        ["git", "-c", f"safe.directory={SOURCE_TREE}", "-C", str(SOURCE_TREE), *args], timeout=15)
    revision = git("rev-parse", "HEAD").decode().strip()
    actor = Path(__file__).resolve()
    assert hashlib.sha256(git("show", f"{revision}:{SOURCE}")).hexdigest() == digest(actor)
    document = json.loads(DRAFT.read_bytes())
    draft, fixture, root = fixture_body(document)
    verify_inputs(draft, fixture)
    quoted = fit(common, fixture)
    print(json.dumps({"fixture_fit": quoted}, sort_keys=True), flush=True)
    if sys.argv[1:] == ["quote"]:
        return
    assert sys.argv[1:] == ["qualify"]
    with common["cycle_lock"]():
        native = bound(quoted["census"])
        support = common["support_tools"]()
        assert 0 <= time.time() - native["recorded_unix_seconds"] < 90
        supplemental = {} if is_recovery() else build_support(common, set(quoted["supplemental"]))
        _, _, current_support, _, _ = support["live_scope"](native, supplemental)
        assert current_support == quoted["supplemental"]
        if is_recovery():
            assert ref(RECOVERY_RELEASE["path"]) == RECOVERY_RELEASE == quoted["release"]
            assert ref(bound(RECOVERY_RELEASE)["roster"]["path"]) == bound(RECOVERY_RELEASE)["roster"]
        else:
            assert common["time_to_cadence"]() > TIMEOUT + 15
            live = common["live_release"](props(common["CADENCE"], common["CADENCE_FIELDS"]))
            assert live[1] == quoted["release"]
        assert not root.exists() and not STATE.exists()
        for name in (UNIT, GUARD_UNIT):
            assert props(name, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        STATE.mkdir(mode=0o750)
        os.chown(STATE, 0, 1000)
        samples = STATE / "guard-receipts"
        samples.mkdir(mode=0o700)
        root.mkdir(mode=0o700)
        os.chown(root, 1000, 1000)
        for key in ("input", "index", "ledger", "output", "receipts", "scratch", "state"):
            directory = root / key
            directory.mkdir(mode=0o700)
            os.chown(directory, 1000, 1000)
        for row in fixture["bindings"]:
            path = Path(row["destination"])
            path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            write_noclobber(path, b"")
        scope = STATE / "scope.json"
        write_noclobber(scope, json_data(document))
        write_noclobber(Path(fixture["manifest_path"]), json_data(fixture["manifest"]))
        runner = STATE / "probe.py"
        write_noclobber(runner, actor.read_bytes())
        evidence = publish(STATE / "fit.json", quoted)
        ready_path = root / "receipts/ready.json"
        stdout = STATE / "probe.stdout"
        stderr = STATE / "probe.stderr"
        write_noclobber(stdout, b"", mode=0o600, gid=0)
        write_noclobber(stderr, b"", mode=0o600, gid=0)
        binds = " ".join(f"{row['path']}:{row['destination']}" for row in fixture["bindings"])
        settings = ("User=1000", "Group=1000", f"AllowedCPUs={CPU}", f"CPUAffinity={CPU}",
                    "MemoryMax=2G", "MemorySwapMax=0", "TasksMax=48", f"RuntimeMaxSec={TIMEOUT}",
                    "Type=exec", "RemainAfterExit=yes", "KillMode=control-group", "OOMPolicy=kill",
                    "PrivateNetwork=yes", "NoNewPrivileges=yes", "ProtectSystem=strict", "ProtectHome=read-only",
                    f"ReadWritePaths={root}", f"ReadOnlyPaths=/tmp /var/tmp {root / 'ledger/compact-indexes'}",
                    f"BindReadOnlyPaths={binds}", f"StandardOutput=append:{stdout}", f"StandardError=append:{stderr}",
                    "LimitFSIZE=2M", "UMask=0077", "Restart=no")
        started = set()
        try:
            run("systemd-run", "--quiet", f"--unit={UNIT}", *(f"--property={item}" for item in settings),
                "/usr/bin/python3", "-IB", str(runner), "probe", str(scope), digest(scope), timeout=15)
            started.add(UNIT)
            def read_ready():
                return json.loads(ready_path.read_bytes()) if ready_path.is_file() else None
            ready = wait_for(read_ready, time.monotonic() + 18, "fixture namespace failed before readiness")
            manager = props(UNIT, "ActiveState,MainPID,InvocationID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax")
            assert manager == {"ActiveState": "active", "MainPID": str(ready["pid"]),
                               "InvocationID": ready["invocation_id"], "ControlGroup": f"/system.slice/{UNIT}",
                               "AllowedCPUs": str(CPU), "MemoryMax": str(RAM), "MemorySwapMax": "0"}
            plan = publish(STATE / "guard-plan.json", {
                "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": UNIT,
                "invocation_id": ready["invocation_id"], "filesystem": "/home/ubuntu",
                "minimum_free_bytes": quoted["guard_floor"], "worker_root": str(root),
                "maximum_root_physical_bytes": HOME_LIMIT, "maximum_worker_vmas": 3_500_000,
                "receipt_directory": str(samples),
            })
            artifact = draft["guard"]
            run(artifact["path"], plan["path"], "--plan-sha256", plan["sha256"],
                "--self-sha256", artifact["sha256"], "--validate-plan-only", timeout=10)
            started.add(GUARD_UNIT)
            run("systemd-run", "--quiet", "--wait", f"--unit={GUARD_UNIT}", "--property=Type=exec",
                f"--property=AllowedCPUs={GUARD_CPU}", f"--property=CPUAffinity={GUARD_CPU}",
                "--property=MemoryMax=1G", "--property=MemorySwapMax=0", "--property=RuntimeMaxSec=15",
                artifact["path"], plan["path"], "--plan-sha256", plan["sha256"],
                "--self-sha256", artifact["sha256"], timeout=20)
            [sample_path] = list(samples.glob("sample-*.json"))
            with os.fdopen(os.open(sample_path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as sample_file:
                stamp = os.fstat(sample_file.fileno())
                assert stat.S_ISREG(stamp.st_mode) and stamp.st_uid == 0 and stamp.st_nlink == 1
                os.fchmod(sample_file.fileno(), 0o400)
                os.fsync(sample_file.fileno())
            sample_ref = ref(sample_path)
            sample = bound(sample_ref)
            assert sample["producer_invocation_id"] == ready["invocation_id"] and sample["workers"] == []
            assert sample["plan_sha256"] == plan["sha256"] and sample["guard_sha256"] == artifact["sha256"]
            assert sample["producer_stop_enabled"] and sample["trip_reason"] is None
            assert sample["root_physical_observation"]["exceeds_budget"] is False
            assert sample["available_bytes"] >= quoted["guard_floor"] and ready["worker_started"] is False
            write_noclobber(STATE / "startup-release.json",
                            json_data({"ready": ready, "guard_sample": sample_ref, "fixture_only": True}))
            def exited():
                row = props(UNIT, "SubState,ExecMainStatus,Result,MainPID,InvocationID")
                return row if row["SubState"] in ("exited", "failed", "dead") else None
            result = wait_for(exited, time.monotonic() + 45, "workerless historical CLI probe timed out")
            assert result == {"SubState": "exited", "ExecMainStatus": "0", "Result": "success",
                              "MainPID": "0", "InvocationID": ready["invocation_id"]}, result
            observed = json.loads(stdout.read_bytes())
            assert observed["fixture_invocation"] == ready["invocation_id"]
            assert observed["worker_started"] is False and len(observed["bindings"]) == 7
        finally:
            for name in sorted(started):
                current = props(name, "ActiveState,Job")
                if current["ActiveState"] not in ("inactive", "failed") or current["Job"]:
                    run("systemctl", "stop", name, timeout=15)
        for name in started:
            assert not (Path("/sys/fs/cgroup/system.slice") / name).exists()
            assert props(name, "MainPID,ControlGroup,Job") == {"MainPID": "0", "ControlGroup": "", "Job": ""}
        os.chmod(stdout, 0o400)
        os.chmod(stderr, 0o400)
        print(json.dumps(publish(STATE / "verified-drain.json", {
            "schema": "foundation-epoch264-114114098-standalone-ext4-workerless-fixture-drain-v1",
            "fixture_scope": ref(scope), "producer": manager, "guard_sample": sample_ref, "fit": evidence,
            "stdout": ref(stdout), "stderr": ref(stderr), "runner": ref(runner),
            "source": revision, "fixture_drained": True, "worker_started": False,
            "namespace_preflight_passed": True, "production_admitted": False, "publication_authorized": False,
        })))


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:2] == ["recovery"]:
        select_recovery()
        del sys.argv[1]
    elif sys.argv[1:2] == ["probe"] and Path(sys.argv[2]).parent == BASE / "horizon264-114114098-standalone-fixture-v2":
        select_recovery()
    if sys.argv[1:2] == ["probe"]:
        assert len(sys.argv) == 4
        probe(Path(sys.argv[2]), sys.argv[3])
    else:
        qualify()
