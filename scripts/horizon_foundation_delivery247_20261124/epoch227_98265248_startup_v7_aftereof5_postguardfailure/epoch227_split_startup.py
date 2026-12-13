"""Publish a guarded startup release for the exact epoch 227 producer."""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time


DOCUMENT_LIMIT = 1 << 20
HEX_INVOCATION = re.compile(r"[a-f0-9]{32}")
SYSTEMD = "/usr/bin/systemctl"
LIBC = ctypes.CDLL(None, use_errno=True)
AT_FDCWD = -100
RENAME_NOREPLACE = 1


def read_document(path, uid, writable=False):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode) and before.st_uid == uid and before.st_nlink == 1
        assert not before.st_mode & (0o022 if writable else 0o222)
        assert 0 < before.st_size <= DOCUMENT_LIMIT
        raw = stream.read(DOCUMENT_LIMIT + 1)
    after = path.lstat()
    assert path.resolve(strict=True) == path and os.path.samestat(before, after)
    assert (before.st_ctime_ns, before.st_size) == (after.st_ctime_ns, len(raw))
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}, json.loads(raw), raw


def systemd_properties(unit, fields):
    raw = subprocess.check_output([SYSTEMD, "show", unit, "--property=" + fields],
                                  text=True, timeout=5)
    return dict(line.split("=", 1) for line in raw.splitlines())


def producer_identity(unit):
    owner = systemd_properties(
        unit, "Id,ActiveState,SubState,MainPID,ControlGroup,InvocationID,ExecMainStartTimestampMonotonic"
    )
    assert owner["Id"] == unit and owner["ActiveState"] == "active" and owner["SubState"] == "running"
    assert owner["ControlGroup"] == f"/system.slice/{unit}"
    assert HEX_INVOCATION.fullmatch(owner["InvocationID"])
    pid = int(owner["MainPID"])
    assert pid > 1
    proc = Path(f"/proc/{pid}")
    start_ticks = int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19])
    return {
        "unit": unit,
        "producer_invocation_id": owner["InvocationID"],
        "main_pid": pid,
        "main_pid_start_ticks": start_ticks,
        "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino,
        "exec_main_start_monotonic_usec": int(owner["ExecMainStartTimestampMonotonic"]),
    }


def require_guard_timer(timer, guard, guard_plan):
    timer_state = systemd_properties(timer, "Id,ActiveState,InvocationID,Triggers")
    assert timer_state["Id"] == timer and timer_state["ActiveState"] == "active"
    assert HEX_INVOCATION.fullmatch(timer_state["InvocationID"])
    service = timer.removesuffix(".timer") + ".service"
    assert timer_state["Triggers"] == service
    properties = systemd_properties(service, "Id,ExecStart")
    assert properties["Id"] == service
    command = [guard["path"], guard_plan["path"], "--plan-sha256",
               guard_plan["sha256"], "--self-sha256", guard["sha256"]]
    expected = "{ path=" + guard["path"] + " ; argv[]=" + " ".join(command) + " ; ignore_errors=no"
    assert properties["ExecStart"].startswith(expected + " ;")
    return timer_state


def candidate_matches(sample, ready, identity, plan, plan_ref, guard, now):
    stamp = sample.get("epoch227_startup")
    if not isinstance(stamp, dict):
        return False
    start = identity["exec_main_start_monotonic_usec"]
    layout = plan["epoch227_split_storage"]
    lease = layout["startup"]["maximum_seconds"] * 1_000_000
    deadline = start + lease
    producer = sample.get("producer", {})
    storage = sample.get("epoch227_split_storage", {})
    observation = storage.get("observation") or {}
    root_observation = sample.get("root_physical_observation") or {}
    errors = ("trip_reason", "worker_observation_error", "root_physical_observation_error",
              "canary_target_error", "target_handoff", "target_handoff_error")
    return (
        stamp.get("schema") == "jetstreamer-epoch227-guarded-startup-v1"
        and all(stamp.get(key) == value for key, value in identity.items())
        and stamp.get("deadline_monotonic_usec") == deadline
        and start <= ready["ready_monotonic_usec"] <= stamp["observed_monotonic_usec"] <= now < deadline
        and sample.get("schema") == "jetstreamer-horizon-standalone-guard-sample-v1"
        and sample.get("producer_invocation_id") == identity["producer_invocation_id"]
        and producer.get("pid") == identity["main_pid"]
        and producer.get("invocation_id") == identity["producer_invocation_id"]
        and producer.get("active") == "active" and producer.get("sub") == "running"
        and producer.get("cgroup") == f"/system.slice/{identity['unit']}"
        and sample.get("guard_sha256") == guard["sha256"]
        and sample.get("plan") == plan_ref["path"] and sample.get("plan_sha256") == plan_ref["sha256"]
        and sample.get("workers") == [] and sample.get("producer_stop_enabled") is True
        and sample.get("canary_target_stop_valid") is False
        and all(field in sample and sample[field] is None for field in errors)
        and "error" in storage and storage["error"] is None
        and storage.get("binding", {}).get("scope") == layout["scope"]
        and sample.get("minimum_free_bytes") == plan["minimum_free_bytes"]
        and sample.get("available_bytes", -1) >= plan["minimum_free_bytes"]
        and observation.get("home_available_bytes") == sample["available_bytes"]
        and sample.get("maximum_root_physical_bytes") == plan["maximum_root_physical_bytes"]
        and root_observation.get("exceeds_budget") is False
        and 0 <= observation.get("scratch_used_bytes", -1) < layout["maximum_scratch_used_bytes"]
        and layout["minimum_free_scratch_inodes"] <= observation.get("scratch_free_inodes", 0) <= 1_048_576
    )


def completed_sample(service, invocation):
    raw = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        f"UNIT={service}", f"INVOCATION_ID={invocation}",
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
    ], timeout=5)
    if not raw:
        return False
    event = json.loads(raw)
    return event["MESSAGE"] == f"{service}: Deactivated successfully."


def trusted_directory(path):
    assert path.resolve(strict=True) == path
    for parent in (path, *path.parents):
        if parent == Path("/var/lib"):
            return
        metadata = parent.lstat()
        assert stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == 0 and not metadata.st_mode & 0o022
    raise AssertionError("startup release is outside /var/lib")


def publish_sample(destination, raw):
    trusted_directory(destination.parent)
    fd, pending = tempfile.mkstemp(prefix=".guard-sample-", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o444)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        rename = LIBC.renameat2(AT_FDCWD, os.fsencode(pending), AT_FDCWD,
                                os.fsencode(destination), RENAME_NOREPLACE)
        if rename != 0:
            raise OSError(ctypes.get_errno(), "renameat2 RENAME_NOREPLACE")
        directory = os.open(destination.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        reference, _, written = read_document(destination, 0)
        assert written == raw
        return reference
    finally:
        Path(pending).unlink(missing_ok=True)


def issue(plan_ref, guard, runner, runner_plan, timer, release_root):
    """Release an already started, workerless runner after its real timer sample."""
    assert os.geteuid() == 0 and __debug__
    current_ref, plan, _ = read_document(Path(plan_ref["path"]), 0)
    assert plan_ref == current_ref
    assert plan["schema"] == "jetstreamer-horizon-standalone-guard-plan-v1"
    identity = producer_identity(plan["unit"])
    assert plan["invocation_id"] == identity["producer_invocation_id"]
    startup = plan["epoch227_split_storage"]["startup"]
    start = identity["exec_main_start_monotonic_usec"]
    assert startup["exec_main_start_monotonic_usec"] == start
    assert startup["main_pid_start_ticks"] == identity["main_pid_start_ticks"]
    assert 1 <= startup["maximum_seconds"] <= 120
    deadline = start + startup["maximum_seconds"] * 1_000_000
    scope = plan["epoch227_split_storage"]["scope"]
    assert scope["mount_namespace_inode"] == identity["mount_namespace_inode"]
    active_timer = require_guard_timer(timer, guard, plan_ref)

    ready_path = Path(plan["worker_root"]) / "receipts/startup-ready.json"
    canary = plan.get("bounded_canary")
    if canary is None:
        assert plan["unit"] in (
            'horizon-qualify-227-v1625-checkpoint-98095759-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98103492-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98103492-repair-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98111185-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98118328-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98125998-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98133478-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98140845-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98148166-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98155903-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98163407-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98170549-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98178132-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98186081-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98193743-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98201772-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98209556-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98217355-v1.service',
            'horizon-qualify-227-v1625-checkpoint-98225281-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98233224-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v2.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v5.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service',
            'horizon-qualify-227-v1625-checkpoint-retained-98265248-v3.service',
            'horizon-qualify-230-adjacent-99587581-split-v1.service',
            'horizon-qualify-230-adjacent-99595323-split-v1.service',
            'horizon-qualify-230-adjacent-99603083-split-v1.service',
            'horizon-qualify-230-adjacent-99610874-split-v1.service',
            'horizon-qualify-230-adjacent-99610874-trace-split-v1.service',
            'horizon-qualify-230-adjacent-99610874-repair-split-v1.service',
            'horizon-qualify-230-adjacent-99610874-cold-cursor-retry-split-v2.service',
            'horizon-qualify-230-adjacent-99610874-scratch-retry-split-v3.service',
            'horizon-qualify-230-adjacent-99610874-scratch-retry-split-v4.service',
            'horizon-qualify-230-retained-99618434-split-v1.service',
            'horizon-qualify-230-retained-99618434-split-fixture-v1.service',
            'horizon-qualify-230-retained-99625903-split-v1.service',
            'horizon-qualify-230-retained-99625903-split-fixture-v1.service',
            'horizon-qualify-264-114072666-retained-split-v1.service',
            'horizon-qualify-264-114072666-retained-split-fixture-v1.service',
            'horizon-qualify-264-114079612-retained-split-v1.service',
            'horizon-qualify-264-114079612-retained-split-fixture-v1.service',
            'horizon-qualify-296-direct-128301969-split-v1.service',
            'horizon-qualify-296-direct-128301969-split-fixture-v1.service',
            'horizon-qualify-296-direct-128311552-split-v1.service',
            'horizon-qualify-296-direct-128311552-split-fixture-v1.service',
        )
    ready_uid = 1000 if canary is None else canary["expected_uid"]
    ready_ref, ready, _ = read_document(ready_path, ready_uid)
    destination = release_root / identity["producer_invocation_id"] / "guard-sample.json"
    assert ready["schema"] == "jetstreamer-epoch227-runner-startup-ready-v1"
    assert all(ready.get(key) == value for key, value in identity.items()
               if key != "exec_main_start_monotonic_usec")
    assert ready["runner_sha256"] == runner["sha256"] and ready["runner_plan_sha256"] == runner_plan["sha256"]
    assert ready["sample_path"] == str(destination) and ready["worker_started"] is False
    trusted_directory(destination.parent)

    while time.monotonic_ns() // 1000 < deadline:
        for path in Path(plan["receipt_directory"]).glob("sample-*.json"):
            invocation = path.stem.removeprefix("sample-")
            assert HEX_INVOCATION.fullmatch(invocation)
            if not completed_sample(active_timer["Triggers"], invocation):
                continue
            source, sample, raw = read_document(path, 0, writable=True)
            assert sample["guard_invocation_id"] == invocation
            now = time.monotonic_ns() // 1000
            if not candidate_matches(sample, ready, identity, plan, plan_ref, guard, now):
                continue
            assert producer_identity(plan["unit"]) == identity
            assert require_guard_timer(timer, guard, plan_ref) == active_timer
            assert read_document(ready_path, ready_uid)[0] == ready_ref
            assert time.monotonic_ns() // 1000 < deadline
            return {
                "producer": identity, "timer": active_timer, "ready": ready_ref,
                "guard_plan": plan_ref, "source_sample": source,
                "published_sample": publish_sample(destination, raw),
            }
        time.sleep(0.1)
    raise RuntimeError("epoch 227 startup lease expired without a healthy post-ready guard sample")
