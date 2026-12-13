"""Wait for the scoped guard sample before executing a sealed checkpoint node."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


# Both modules are installed side by side in the sealed runtime directory.
issuer_spec = importlib.util.spec_from_file_location(
    "split_startup", Path(__file__).with_name("epoch227_split_startup.py")
)
split_startup = importlib.util.module_from_spec(issuer_spec)
issuer_spec.loader.exec_module(split_startup)

CHECKPOINT_STORAGE = {
    "98095759": 12 << 30,
    "98103492": 12 << 30,
    "98103492-repair": 12 << 30,
    "98111185": 16 << 30,
    "98118328": 20 << 30,
    "98125998": 24 << 30,
    "98133478": 28 << 30,
    "98140845": 32 << 30,
    "98148166": 6 << 30,
    "98155903": 6 << 30,
    "98163407": 6 << 30,
    "98170549": 12 << 30,
    "98178132": 12 << 30,
    "98186081": 12 << 30,
    "98193743": 12 << 30,
    "98201772": 16 << 30,
    "98209556": 18 << 30,
    "98217355": 5 << 30,
    "98225281": 5 << 30,
    "retained-98233224": 5 << 30,
    "retained-98241655": 10 << 30,
    "retained-98249569": 16 << 30,
    "retained-98257605": 16 << 30,
    "retained-98265248": 20 << 30,
}
TRACE_230_UNIT = "horizon-qualify-230-adjacent-99610874-trace-split-v1.service"
REPAIR_230_UNIT = "horizon-qualify-230-adjacent-99610874-repair-split-v1.service"
COLD_CURSOR_RETRY_230_UNIT = "horizon-qualify-230-adjacent-99610874-cold-cursor-retry-split-v2.service"
SCRATCH_RETRY_230_UNIT = "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v3.service"
SCRATCH_RETRY_V4_230_UNIT = "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v4.service"
RETAINED_230_UNITS = {
    "horizon-qualify-230-retained-99618434-split-v1.service": (99618434, 8),
    "horizon-qualify-230-retained-99618434-split-fixture-v1.service": (99618434, 8),
    "horizon-qualify-230-retained-99625903-split-v1.service": (99625903, 10),
    "horizon-qualify-230-retained-99625903-split-fixture-v1.service": (99625903, 10),
}
ADJACENT_230_CHECKPOINTS = {
    TRACE_230_UNIT: 99610874,
    REPAIR_230_UNIT: 99610874,
    COLD_CURSOR_RETRY_230_UNIT: 99610874,
    SCRATCH_RETRY_230_UNIT: 99610874,
    SCRATCH_RETRY_V4_230_UNIT: 99610874,
    "horizon-qualify-230-adjacent-99587581-split-v1.service": 99587581,
    "horizon-qualify-230-adjacent-99595323-split-v1.service": 99595323,
    "horizon-qualify-230-adjacent-99603083-split-v1.service": 99603083,
    "horizon-qualify-230-adjacent-99610874-split-v1.service": 99610874,
}


def record(path, document):
    # A completed readiness file has exactly one link.
    pending = path.with_suffix(".pending")
    with pending.open("x") as stream:
        json.dump(document, stream, sort_keys=True)
        stream.write("\n")
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    result = split_startup.LIBC.renameat2(
        split_startup.AT_FDCWD, os.fsencode(pending), split_startup.AT_FDCWD,
        os.fsencode(path), split_startup.RENAME_NOREPLACE,
    )
    if result != 0:
        raise OSError(split_startup.ctypes.get_errno(), "renameat2 RENAME_NOREPLACE")
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def accept_sample(sample, ready, plan, now, home_bytes):
    stamp = sample["epoch227_startup"]
    producer = sample["producer"]
    start, deadline = stamp["exec_main_start_monotonic_usec"], stamp["deadline_monotonic_usec"]
    assert sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
    assert stamp["schema"] == "jetstreamer-epoch227-guarded-startup-v1"
    for key in ("unit", "producer_invocation_id", "main_pid", "main_pid_start_ticks", "mount_namespace_inode"):
        assert stamp[key] == ready[key], f"foreign guard startup identity: {key}"
    assert sample["producer_invocation_id"] == ready["producer_invocation_id"]
    assert producer["invocation_id"] == ready["producer_invocation_id"]
    assert producer["pid"] == ready["main_pid"] and producer["cgroup"] == f"/system.slice/{ready['unit']}"
    assert producer["active"] == "active" and producer["sub"] == "running"
    assert deadline - start == plan["startup_seconds"] * 1_000_000
    assert start <= ready["ready_monotonic_usec"] <= stamp["observed_monotonic_usec"] <= now < deadline
    assert sample["plan"] == plan["guard_plan_path"] and sample["guard_sha256"] == plan["guard_sha256"]
    assert sample["producer_stop_enabled"] is True and sample["workers"] == []
    assert sample["trip_reason"] is None and sample["epoch227_split_storage"]["error"] is None
    assert sample["minimum_free_bytes"] == plan["minimum_free_bytes"]
    assert sample["maximum_root_physical_bytes"] == home_bytes
    assert sample["root_physical_observation"]["exceeds_budget"] is False
    assert sample["available_bytes"] >= plan["minimum_free_bytes"]
    return deadline


def run(plan_path, plan_sha):
    reference, plan, _ = split_startup.read_document(plan_path, 0)
    assert reference["sha256"] == plan_sha
    unit, invocation = plan["unit"], os.environ["INVOCATION_ID"]
    assert split_startup.HEX_INVOCATION.fullmatch(invocation)
    private = Path("/home/ubuntu/.jetstreamer-private")
    direct_296_checkpoints = {
        "horizon-qualify-296-direct-128301969-split-v1.service": 128301969,
        "horizon-qualify-296-direct-128301969-split-fixture-v1.service": 128301969,
        "horizon-qualify-296-direct-128311552-split-v1.service": 128311552,
        "horizon-qualify-296-direct-128311552-split-fixture-v1.service": 128311552,
    }
    retained_264_checkpoints = {
        "horizon-qualify-264-114072666-retained-split-v1.service": 114072666,
        "horizon-qualify-264-114072666-retained-split-fixture-v1.service": 114072666,
        "horizon-qualify-264-114079612-retained-split-v1.service": 114079612,
        "horizon-qualify-264-114079612-retained-split-fixture-v1.service": 114079612,
    }
    if unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v6.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v6'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v4'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v5.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v5'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v4'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v3.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v3'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit == 'horizon-qualify-227-v1625-checkpoint-retained-98265248-v2.service':
        assert plan['schema'] == 'foundation-epoch227-checkpoint-98265248-retained-startup-v2'
        home_bytes = (20 << 30) + (80 << 20)
        run_root = private / 'qualification-227-v1625-retained-98265248-v1'
    elif unit in retained_264_checkpoints:
        checkpoint = retained_264_checkpoints[unit]
        assert plan["schema"] == f"foundation-epoch264-{checkpoint}-retained-split-startup-v1"
        home_bytes = 8 << 30
        leaf = unit.removeprefix("horizon-qualify-").removesuffix(".service")
        run_root = private / f"qualification-{leaf}"
    elif unit in direct_296_checkpoints:
        checkpoint = direct_296_checkpoints[unit]
        assert plan["schema"] == f"foundation-epoch296-direct-{checkpoint}-split-startup-v1"
        home_bytes = 10 << 30
        leaf = unit.removeprefix("horizon-qualify-").removesuffix(".service")
        run_root = private / f"qualification-{leaf}"
    elif unit in RETAINED_230_UNITS:
        checkpoint, home_gib = RETAINED_230_UNITS[unit]
        assert plan["schema"] == f"foundation-epoch230-retained-{checkpoint}-split-startup-v1"
        home_bytes = home_gib << 30
        leaf = unit.removeprefix("horizon-qualify-").removesuffix(".service")
        run_root = private / f"qualification-{leaf}"
    elif unit in ADJACENT_230_CHECKPOINTS:
        checkpoint = ADJACENT_230_CHECKPOINTS[unit]
        assert plan["schema"] == f"foundation-epoch230-adjacent-{checkpoint}-startup-v1"
        suffix = {
            TRACE_230_UNIT: "trace-split-v1",
            REPAIR_230_UNIT: "repair-split-v1",
            COLD_CURSOR_RETRY_230_UNIT: "cold-cursor-retry-split-v2",
            SCRATCH_RETRY_230_UNIT: "scratch-retry-split-v3",
            SCRATCH_RETRY_V4_230_UNIT: "scratch-retry-split-v4",
        }.get(unit, "split-v1")
        if unit == SCRATCH_RETRY_V4_230_UNIT:
            home_bytes = 4 << 30
        else:
            home_bytes = (8 if suffix == "split-v1" else 3) << 30
        run_root = private / f"qualification-230-adjacent-{checkpoint}-{suffix}"
    else:
        prefix, suffix = "horizon-qualify-227-v1625-checkpoint-", "-v1.service"
        assert unit.startswith(prefix) and unit.endswith(suffix)
        checkpoint = unit.removeprefix(prefix).removesuffix(suffix)
        assert checkpoint in CHECKPOINT_STORAGE
        if checkpoint in ("retained-98233224", "retained-98241655", "retained-98249569", "retained-98257605", "retained-98265248"):
            suffix = checkpoint.removeprefix("retained-")
            assert plan["schema"] == f"foundation-epoch227-checkpoint-{suffix}-retained-startup-v1"
        else:
            assert plan["schema"] == f"foundation-epoch227-checkpoint-{checkpoint}-startup-v1"
        home_bytes = CHECKPOINT_STORAGE[checkpoint] + (80 << 20)
        run_root = private / f"qualification-227-v1625-{checkpoint}-v1"
    assert Path(plan["run_root"]) == run_root and 1 <= plan["startup_seconds"] <= 120
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{unit}"
    command = plan["argv"]
    executable = Path(command[0])
    assert executable.resolve(strict=True) == executable and executable.is_file()
    with executable.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == plan["node_sha256"]
    destination = Path(plan["release_root"]) / invocation / "guard-sample.json"
    proc = Path("/proc/self")
    ready = {
        "schema": "jetstreamer-epoch227-runner-startup-ready-v1",
        "unit": unit, "producer_invocation_id": invocation, "main_pid": os.getpid(),
        "main_pid_start_ticks": int((proc / "stat").read_text().rsplit(") ", 1)[1].split()[19]),
        "mount_namespace_inode": (proc / "ns/mnt").stat().st_ino,
        "ready_monotonic_usec": time.monotonic_ns() // 1000,
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runner_plan_sha256": plan_sha, "sample_path": str(destination), "worker_started": False,
    }
    record(run_root / "receipts/startup-ready.json", ready)
    while time.monotonic_ns() // 1000 < ready["ready_monotonic_usec"] + plan["startup_seconds"] * 1_000_000:
        try:
            split_startup.trusted_directory(destination.parent)
            sample_ref, sample, _ = split_startup.read_document(destination, 0)
        except FileNotFoundError:
            time.sleep(0.05)
            continue
        deadline = accept_sample(sample, ready, plan, time.monotonic_ns() // 1000, home_bytes)
        record(run_root / "receipts/startup-consumed.json", {"sample": sample_ref, "plan": reference})
        assert time.monotonic_ns() // 1000 < deadline, "guard startup sample expired before exec"
        os.execv(executable, command)
    raise RuntimeError("guard startup sample was not released before the original deadline")


if __name__ == "__main__":
    if not __debug__ or os.geteuid() != 1000 or len(sys.argv) != 3:
        raise SystemExit("Checkpoint startup requires UID 1000, assertions and a sealed plan")
    run(Path(sys.argv[1]), sys.argv[2])
