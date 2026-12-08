"""Issue and consume the epoch 229 disk-backed trace startup guard receipt."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


native = sibling("epoch227_split_startup")
record = sibling("epoch229_demotion_startup").record

UNIT = "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1")
STATE = Path("/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1")
GUARD = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
GUARD_SHA = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
GUARD_TIMER = "horizon-229-hourly-98978468-bank98977566-trace-protective-v1.timer"
STARTUP_SECONDS = 90
TREE_TRIP = 136 << 30

FIXTURE_UNIT = "horizon-qualify-229-hourly-98977566-trace-disk-fixture-v2.service"
FIXTURE_ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98977566-trace-disk-fixture-v2")
FIXTURE_STATE = Path("/var/lib/jetstreamer/horizon229-98977566-trace-disk-fixture-v2")
FIXTURE_TIMER = "horizon-229-hourly-98977566-trace-disk-fixture-guard-v2.timer"
FIXTURE_CAP = 4 << 20


def scope(plan):
    assert plan["schema"] == "foundation-epoch229-disk-trace-startup-v1"
    if plan["unit"] == UNIT:
        root, state, timer, cap = ROOT, STATE, GUARD_TIMER, TREE_TRIP
        node = Path("/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1/images/jetstreamer-node")
    else:
        assert plan["unit"] == FIXTURE_UNIT
        root, state, timer, cap = FIXTURE_ROOT, FIXTURE_STATE, FIXTURE_TIMER, FIXTURE_CAP
        node = state / "inert"
        assert plan["argv"][1:] == [str(root / "receipts/inert-executed.json")]
    assert plan["run_root"] == str(root) and plan["argv"][0] == str(node)
    assert plan["guard_plan_path"] == str(state / "guard-plan.json")
    assert plan["release_root"] == str(state / "startup")
    assert plan["guard"] == {"path": GUARD, "sha256": GUARD_SHA}
    assert plan["maximum_root_physical_bytes"] == cap and plan["minimum_free_bytes"] > 0
    assert isinstance(plan["readonly_inputs"], list) and plan["readonly_inputs"]
    return root, state, timer


def mount_view(mountinfo, target):
    """Find the nearest covering mount. Later entries cover earlier equal paths."""
    selected = None
    for line in mountinfo.splitlines():
        mount, marker, filesystem = line.partition(" - ")
        if not marker:
            continue
        left, right = mount.split(), filesystem.split()
        if len(left) < 6 or len(right) < 3:
            continue
        path = Path(left[4])
        if target.is_relative_to(path) and (selected is None or len(path.parts) >= len(selected[0].parts)):
            selected = path, right[0], set(left[5].split(","))
    return selected


def check_storage(root, proc, plan):
    namespace = proc / "root"
    view = namespace / root.relative_to("/")
    stored = view.stat()
    assert (stored.st_dev, stored.st_ino) == (root.stat().st_dev, root.stat().st_ino)
    assert stored.st_dev == Path("/home/ubuntu").stat().st_dev
    assert (stored.st_uid, stored.st_gid, stored.st_mode & 0o777) == (1000, 1000, 0o700)
    mountinfo = (proc / "mountinfo").read_text()
    storage = ("receipts", "scratch", "output", "state") if plan["unit"] == UNIT else ("receipts",)
    for leaf in storage:
        target = root / leaf
        path, filesystem, options = mount_view(mountinfo, target)
        visible = namespace / target.relative_to("/")
        assert visible.stat().st_dev == stored.st_dev and filesystem == "ext4" and "rw" in options, target
        assert path.is_relative_to(root) or root.is_relative_to(path), target
    for row in plan["readonly_inputs"]:
        source, target = Path(row["source"]), Path(row["target"])
        assert target.is_relative_to(root / "ledger")
        t = namespace / target.relative_to("/")
        source_stat, target_stat = source.stat(), t.stat()
        assert (source_stat.st_dev, source_stat.st_ino, source_stat.st_size, source_stat.st_mtime_ns,
                source_stat.st_ctime_ns) == tuple(row["stamp"])
        assert os.path.samestat(source_stat, target_stat), target
        path, filesystem, options = mount_view(mountinfo, target)
        assert path == target and filesystem == "ext4" and "ro" in options, target
    relative = f"/system.slice/{plan['unit']}"
    assert (proc / "cgroup").read_text().strip() == "0::" + relative
    cg = Path("/sys/fs/cgroup" + relative)
    if plan["unit"] == UNIT:
        limits = {"memory.max": str(128 << 30), "memory.swap.max": "0", "cpuset.cpus.effective": "0-5,24-25"}
    else:
        limits = {"memory.max": str(256 << 20), "memory.swap.max": "0", "cpuset.cpus.effective": "24"}
    assert all((cg / key).read_text().strip() == value for key, value in limits.items()), limits


def matches(sample, ready, plan):
    owner = sample["producer"]
    observation = sample["root_physical_observation"]
    healthy = (
        sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
        and owner["active"] == "active"
        and owner["sub"] == "running"
        and owner["cgroup"] == f"/system.slice/{ready['unit']}"
        and owner["pid"] == ready["main_pid"]
        and owner["invocation_id"] == sample["producer_invocation_id"] == ready["producer_invocation_id"]
        and owner["restarts"] == 0
        and owner["kill_mode"] == "control-group"
        and sample["plan"] == plan["guard_plan_path"]
        and sample["guard_sha256"] == plan["guard"]["sha256"]
        and sample["workers"] == []
        and sample["producer_stop_enabled"] is True
        and sample["minimum_free_bytes"] == plan["minimum_free_bytes"]
        and sample["available_bytes"] >= plan["minimum_free_bytes"]
        and sample["maximum_root_physical_bytes"] == plan["maximum_root_physical_bytes"]
        and all(sample[key] is None for key in (
            "trip_reason", "worker_observation_error", "root_physical_observation_error"
        ))
        and observation["exceeds_budget"] is False
        and 0 <= observation["conservative_physical_bytes"] < plan["maximum_root_physical_bytes"]
    )
    return healthy


def issue(plan_path, plan_sha):
    """Release a held producer only after its healthy post-readiness timer sample."""
    assert os.geteuid() == 0 and __debug__
    runner_plan, plan, _ = native.read_document(plan_path, 0)
    assert runner_plan["sha256"] == plan_sha
    root, state, timer = scope(plan)
    guard_ref, guard, _ = native.read_document(Path(plan["guard_plan_path"]), 0)
    identity = native.producer_identity(plan["unit"])
    invocation = identity["producer_invocation_id"]
    check_storage(root, Path(f"/proc/{identity['main_pid']}"), plan)
    assert guard == {
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
        "unit": plan["unit"], "invocation_id": invocation, "filesystem": "/home/ubuntu",
        "minimum_free_bytes": plan["minimum_free_bytes"],
        "worker_root": str(root), "maximum_worker_vmas": 3_500_000,
        "maximum_root_physical_bytes": plan["maximum_root_physical_bytes"],
        "receipt_directory": str(state / "guard-receipts"),
    }
    active_timer = native.require_guard_timer(timer, plan["guard"], guard_ref)
    ready_path = root / "receipts/startup-ready.json"
    ready_ref, ready, _ = native.read_document(ready_path, 1000)
    destination = state / "startup" / invocation / "guard-sample.json"
    native.trusted_directory(destination.parent)
    assert ready["schema"] == "foundation-epoch229-disk-trace-startup-ready-v1"
    assert all(ready[key] == value for key, value in identity.items() if key != "exec_main_start_monotonic_usec")
    assert ready["runner_plan_sha256"] == plan_sha and ready["sample_path"] == str(destination)
    assert ready["runner_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    assert ready["worker_started"] is False
    start = identity["exec_main_start_monotonic_usec"]
    deadline = start + STARTUP_SECONDS * 1_000_000
    assert start <= ready["ready_monotonic_usec"] < deadline

    while time.monotonic_ns() // 1000 < deadline:
        for path in (state / "guard-receipts").glob("sample-*.json"):
            sample_invocation = path.stem.removeprefix("sample-")
            assert native.HEX_INVOCATION.fullmatch(sample_invocation)
            if not native.completed_sample(active_timer["Triggers"], sample_invocation):
                continue
            source, sample, raw = native.read_document(path, 0, writable=True)
            assert sample["guard_invocation_id"] == sample_invocation
            assert sample["plan_sha256"] == guard_ref["sha256"]
            if path.stat().st_mtime_ns < ready["ready_realtime_ns"] or not matches(sample, ready, plan):
                continue
            if not ready["ready_realtime_ns"] // 1_000_000_000 <= sample["recorded_unix_seconds"] <= time.time():
                continue
            assert native.producer_identity(plan["unit"]) == identity
            check_storage(root, Path(f"/proc/{identity['main_pid']}"), plan)
            assert native.require_guard_timer(timer, plan["guard"], guard_ref) == active_timer
            assert native.read_document(ready_path, 1000)[0] == ready_ref
            assert time.monotonic_ns() // 1000 < deadline
            return {
                "producer": identity, "timer": active_timer, "ready": ready_ref, "guard_plan": guard_ref,
                "source_sample": source, "published_sample": native.publish_sample(destination, raw),
            }
        time.sleep(0.1)
    raise RuntimeError("epoch 229 startup lease expired before a healthy whole-tree sample")


def run(plan_path, plan_sha):
    """Keep the producer inert until the root-owned guard release is readable."""
    assert os.geteuid() == 1000 and __debug__
    plan_ref, plan, _ = native.read_document(plan_path, 0)
    assert plan_ref["sha256"] == plan_sha
    root, state, _ = scope(plan)
    invocation = os.environ["INVOCATION_ID"]
    assert native.HEX_INVOCATION.fullmatch(invocation)
    command = plan["argv"]
    executable = Path(command[0])
    assert executable.resolve(strict=True) == executable and executable.is_file()
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == plan["node_sha256"]
    proc = Path("/proc/self")
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{plan['unit']}"
    check_storage(root, proc, plan)
    if plan["unit"] == UNIT:
        assert os.environ.get("JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE") == "1"
        assert "JETSTREAMER_EPOCH229_BANK_TRACE_DIR" not in os.environ
    destination = state / "startup" / invocation / "guard-sample.json"
    ready = {
        "schema": "foundation-epoch229-disk-trace-startup-ready-v1",
        "unit": plan["unit"], "producer_invocation_id": invocation, "main_pid": os.getpid(),
        "main_pid_start_ticks": int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19]),
        "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino,
        "ready_monotonic_usec": time.monotonic_ns() // 1000, "ready_realtime_ns": time.time_ns(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runner_plan_sha256": plan_sha, "sample_path": str(destination), "worker_started": False,
    }
    record(root / "receipts/startup-ready.json", ready)
    deadline = ready["ready_monotonic_usec"] + STARTUP_SECONDS * 1_000_000
    while time.monotonic_ns() // 1000 < deadline:
        try:
            native.trusted_directory(destination.parent)
            sample_ref, sample, _ = native.read_document(destination, 0)
        except FileNotFoundError:
            time.sleep(0.05)
            continue
        assert matches(sample, ready, plan)
        assert ready["ready_realtime_ns"] // 1_000_000_000 <= sample["recorded_unix_seconds"] <= time.time()
        record(root / "receipts/startup-consumed.json", {"sample": sample_ref, "plan": plan_ref})
        assert time.monotonic_ns() // 1000 < deadline
        check_storage(root, proc, plan)
        os.execv(executable, command)
    raise RuntimeError("epoch 229 startup guard did not release the worker")


if __name__ == "__main__":
    assert len(sys.argv) == 4 and __debug__
    action, path, checksum = sys.argv[1:]
    if action == "--issue":
        print(json.dumps(issue(Path(path), checksum), sort_keys=True))
    else:
        assert action == "--run"
        run(Path(path), checksum)
