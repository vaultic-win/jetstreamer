"""Bind the epoch 229 disk-backed namespace to the invocation’s startup guard."""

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
disk_layout = sibling("disk_layout")

UNIT = "horizon-qualify-229-99001853-retained-disk-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1")
STATE = Path("/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1")
GUARD = "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard"
GUARD_SHA = "12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9"
PROFILE = Path("/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1/profile.json")
PROFILE_SHA = "643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99"
GUARD_TIMER = "horizon-229-99001853-retained-disk-protective-v1.timer"
STARTUP_SECONDS = 90
HOME_CAP = 412316860416

NODE = Path("/var/lib/jetstreamer/horizon229-99001853-retained-namespace-dec13-v1/jetstreamer-node")


def scope(plan):
    assert plan["schema"] == "foundation-epoch229-99001853-retained-disk-startup-v1"
    assert plan["unit"] == UNIT
    root, state, timer, cap, node = ROOT, STATE, GUARD_TIMER, HOME_CAP, NODE
    profile_ref, profile, _ = native.read_document(state / "profile.json", 0)
    assert plan["profile"] == {"path": str(PROFILE), "sha256": PROFILE_SHA}
    assert profile_ref["sha256"] == PROFILE_SHA
    assert profile["schema"] == "foundation-epoch229-99001853-retained-disk-runtime-profile-v1"
    assert profile["unit"] == UNIT and profile["run_root"] == str(root)
    assert profile["node"]["path"] == str(node) and profile["node"]["sha256"] == plan["node_sha256"]
    assert profile["slots"] == [98978469, 99001853]
    assert profile["namespace_qualified"] is profile["copied_worker_eof_qualified"] is True
    assert profile["replay_placement_pending"] is profile["resource_envelope_pending"] is False
    assert profile["replay_admitted"] is profile["strict_overlap_verified"] is False
    assert profile["worker"]["sha256"] == "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017"
    assert profile["retained_checkpoints"][1] == profile["strict_overlap_required"]["checkpoint"]
    assert profile["required_signed_repair_count"] == 21
    assert profile["expected_positions"] == 23385 and profile["strict_overlap_required"]["positions"] == 15636
    assert profile["guard_timer"] == timer and profile["ext4_layout_helper"]["sha256"] == plan["disk_layout_sha256"]
    assert profile["parent_confirmation"] == {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-parent-build-dec12-v2/postexit-confirmed.json', 'sha256': 'c8188b9df4f3102096bb304cafdc61cf9fe78291a2259a8f3b25ba8186153ac3'}
    assert profile["exact_disk_namespace_fixture"] == {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-fixture-receipts-dec13-v1/verified-drain.json', 'sha256': 'c3bf11fffd2b04d6ac75eafc1da836000d56095beb9993c8ef553cd15c5d3568'}
    assert profile["copied_worker_eof_drain"] == {'path': '/var/lib/jetstreamer/horizon229-99001853-retained-worker-eof-dec13-v1/verified-drain.json', 'sha256': '2b2d29ce2da9fdb00cb6cb4da99e4701089606058618dc235cf5b43d342c9985'}
    assert profile["argv"] == plan["argv"] and profile["tmpfs_bytes"] == 0
    assert profile["disk_bytes_whole_tree"] == cap and profile["publication_authorized"] is False
    assert plan["run_root"] == str(root) and plan["argv"][0] == str(node)
    assert plan["guard_plan_path"] == str(state / "guard-plan.json")
    assert plan["release_root"] == str(state / "startup")
    assert plan["guard"] == {"path": GUARD, "sha256": GUARD_SHA}
    assert plan["maximum_root_physical_bytes"] == cap and plan["minimum_free_bytes"] > 0
    return root, state, timer, profile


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
        and sample["r2_mutations"] is sample["remote_mutations"] is sample["scratch_deleted"] is False
        and 0 <= time.time() - sample["recorded_unix_seconds"] < 18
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


"""Capture the next real systemd guard activation before releasing the producer."""
import subprocess


def timer_deadline(timer, state, guard, guard_ref):
    assert timer == GUARD_TIMER and state["Id"] == timer
    service = timer.removesuffix(".timer") + ".service"
    assert state["Triggers"] == service and state["ActiveState"] == "active"
    assert native.HEX_INVOCATION.fullmatch(state["InvocationID"])
    encoded = "".join(c if c.isalnum() else "_%02x" % ord(c) for c in timer)
    args = ["busctl", "get-property", "org.freedesktop.systemd1",
            "/org/freedesktop/systemd1/unit/" + encoded,
            "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic"]

    def observed_deadline():
        kind, raw = subprocess.check_output(args, text=True, timeout=3).split()
        assert kind == "t" and raw.isascii() and raw.isdecimal()
        return int(raw)

    due = observed_deadline()
    assert native.require_guard_timer(timer, guard, guard_ref) == state
    assert observed_deadline() == due
    now = time.monotonic_ns() // 1000
    # The recurring timer is armed five seconds after the last inactive event.
    assert 0 < due - now <= 6_000_000
    return {"timer_invocation": state["InvocationID"],
            "observed_monotonic_usec": now, "next_elapse_monotonic_usec": due}


def issue(plan_path, plan_sha):
    """Release a held producer only after its healthy post-readiness timer sample."""
    assert os.geteuid() == 0 and __debug__
    runner_plan, plan, _ = native.read_document(plan_path, 0)
    assert runner_plan["sha256"] == plan_sha
    root, state, timer, profile = scope(plan)
    assert hashlib.sha256(Path(disk_layout.__file__).read_bytes()).hexdigest() == plan["disk_layout_sha256"]
    canonical, _, _ = native.read_document(PROFILE, 0)
    assert canonical == plan["profile"]
    guard_ref, guard, _ = native.read_document(Path(plan["guard_plan_path"]), 0)
    identity = native.producer_identity(plan["unit"])
    invocation = identity["producer_invocation_id"]
    assert guard == {
        "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
        "unit": plan["unit"], "invocation_id": invocation, "filesystem": "/home/ubuntu",
        "minimum_free_bytes": plan["minimum_free_bytes"],
        "worker_root": str(root), "maximum_worker_vmas": 3_500_000,
        "maximum_root_physical_bytes": plan["maximum_root_physical_bytes"],
        "receipt_directory": str(state / "guard-receipts"),
    }
    layout = disk_layout.attest(profile, plan["unit"], invocation)
    owner = layout["owner"]
    assert disk_layout.cpu_set(owner["AllowedCPUs"]) == set([0, 1, 2, 3, 4, 5])
    assert os.sched_getaffinity(int(owner["MainPID"])) == set([0, 1, 2, 3, 4, 5])
    assert int(owner["MemoryMax"]) == profile["producer_ram_bytes"] and owner["MemorySwapMax"] == "0"
    active_timer = native.require_guard_timer(timer, plan["guard"], guard_ref)
    ready_path = root / "receipts/startup-ready.json"
    ready_ref, ready, _ = native.read_document(ready_path, 1000)
    destination = state / "startup" / invocation / "guard-sample.json"
    native.trusted_directory(destination.parent)
    assert ready["schema"] == "foundation-epoch229-99001853-retained-disk-startup-ready-v1"
    assert all(ready[key] == value for key, value in identity.items() if key != "exec_main_start_monotonic_usec")
    assert ready["runner_plan_sha256"] == plan_sha and ready["sample_path"] == str(destination)
    assert ready["runner_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    assert ready["worker_started"] is False
    assert ready["mount_namespace_inode"] == layout["mount_namespace_inode"]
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
            assert native.require_guard_timer(timer, plan["guard"], guard_ref) == active_timer
            assert native.read_document(ready_path, 1000)[0] == ready_ref
            assert time.monotonic_ns() // 1000 < deadline
            assert disk_layout.attest(profile, plan["unit"], invocation) == layout
            clock = timer_deadline(timer, active_timer, plan["guard"], guard_ref)
            assert time.monotonic_ns() // 1000 < min(deadline, clock["next_elapse_monotonic_usec"])
            return {
                "guard_deadline": clock,
                "disk_layout": layout, "producer": identity, "timer": active_timer, "ready": ready_ref, "guard_plan": guard_ref,
                "source_sample": source, "published_sample": native.publish_sample(destination, raw),
            }
        time.sleep(0.1)
    raise RuntimeError("epoch 229 startup lease expired before a healthy whole-tree sample")


def run(plan_path, plan_sha):
    """Keep the producer inert until the root-owned guard release is readable."""
    assert os.geteuid() == 1000 and __debug__
    plan_ref, plan, _ = native.read_document(plan_path, 0)
    assert plan_ref["sha256"] == plan_sha
    root, state, _, profile = scope(plan)
    assert all(os.environ.get(key) == value for key, value in profile["environment"].items())
    invocation = os.environ["INVOCATION_ID"]
    assert native.HEX_INVOCATION.fullmatch(invocation)
    command = plan["argv"]
    executable = Path(command[0])
    assert executable.resolve(strict=True) == executable and executable.is_file()
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == plan["node_sha256"]
    proc = Path("/proc/self")
    assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{plan['unit']}"
    destination = state / "startup" / invocation / "guard-sample.json"
    ready = {
        "schema": "foundation-epoch229-99001853-retained-disk-startup-ready-v1",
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
        assert ready["main_pid_start_ticks"] == int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])
        assert ready["mount_namespace_inode"] == (proc / "ns/mnt").stat().st_ino
        assert ready["ready_realtime_ns"] // 1_000_000_000 <= sample["recorded_unix_seconds"] <= time.time()
        record(root / "receipts/startup-consumed.json", {"sample": sample_ref, "plan": plan_ref})
        assert time.monotonic_ns() // 1000 < deadline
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
