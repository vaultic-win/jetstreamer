"""Admit and verify the drained epoch 231 retained-bootstrap overlap."""

import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from epoch266_extension_overlap import BASE, LOCK, binding, bound, properties, record, ticks


STATE = BASE / "horizon231-hourly-99819190-overlap-production-v1"
UNIT = "foundation-231-99819190-private-overlap-v1.service"
FINISH = "qa-231-99819190-private-overlap-finish-v1.service"
IMAGE = BASE / "horizon231-hourly-99819190-overlap-build-v2/output/horizon266-overlap-compare"
ROSTER = BASE / "horizon231-hourly-99819190-overlap-roster-build-v2/horizon-native262-foundation-roster"
ROSTER_SHA256 = "c5d6542841507cd0ae34bec89d04eb4d23ec3c6bc344673837a87a7ffa4d7d40"
TERMINAL = BASE / "horizon231-hourly-99819190-runtime-v1/terminal.json"
RETRY_STATE = BASE / "horizon231-hourly-99819190-runtime-v2"
RETRY_IMAGE = BASE / "horizon231-99819190-retry-overlap-build-v1/output/horizon266-overlap-compare"
RETRY_LAUNCH = {
    "path": str(RETRY_STATE / "cadence-registration.json"),
    "sha256": "ea3cf5a639d3b4bfddff362859e536d4d51855055d4e8b2a131210997c10483f",
}
RETRY_ROSTER = BASE / "horizon231-99819190-retry-overlap-roster-v1/horizon-native262-foundation-roster"
SOURCE = BASE / "horizon231-hourly-99819190-overlap-source-v2/source-qualification.json"
SITE = Path("/home/ubuntu")
MEMORY = 4 << 30
DISK = 16 << 20
CPUS = "48-49"
INVOCATION = "3778f57ff60c4c6eb38739497e3deac1"
SUCCESS_MESSAGE = "7ad2d189f7e94e70a38c781354912448"
SCOPE = "epoch231_overlap_quote"


def checked_scope(reference):
    fit = bound(reference)
    scope = fit[SCOPE]
    capacity = fit["capacity"]
    assert fit["schema"] == "foundation-epoch231-99819190-overlap-roster-v1" and fit["epoch"] == 231
    assert fit["admission_issued"] is False and fit["publication_authorized"] is False
    assert capacity["fits"] is True and capacity["cpus"] == "48 49"
    assert capacity["candidate_total_memory_bytes"] == scope["memory_bytes"] == MEMORY
    assert capacity["candidate_disk_bytes"] == scope["disk_bytes"] == DISK
    assert scope["cpus"] == CPUS and scope["exclusive_cpus"] == "48-49,112-113" and scope["unit"] == UNIT
    assert scope["publication_authorized"] is False
    assert (scope["first_slot"], scope["last_slot"], scope["positions"]) == (99_803_090, 99_811_168, 8079)
    assert scope["source_qualification"] == binding(SOURCE)
    terminal_sha = scope["terminal"]["sha256"]
    retry = scope["terminal"]["path"] == str(RETRY_STATE / "terminal.json")
    if retry:
        terminal = RETRY_STATE / "terminal.json"
        image = RETRY_IMAGE
        invocation = bound(RETRY_LAUNCH)["invocation_id"]
        argv = [str(image), "compare-hourly231-retry-overlap", terminal_sha, RETRY_LAUNCH["sha256"]]
    else:
        terminal, image, invocation = TERMINAL, IMAGE, INVOCATION
        argv = [str(image), "compare-hourly231-retained-overlap", terminal_sha]
    assert scope["binary"] == binding(image) and scope["terminal"] == binding(terminal)
    assert scope["argv"] == argv
    source = bound(scope["source_qualification"])["result"]
    predecessor = bound(source["terminal"])["private_output"]
    successor = bound(scope["terminal"])
    assert source["archive"] == predecessor["archive"]
    assert successor["invocation_id"] == invocation and successor["guard_drained"] is True
    assert successor["failure"] is None and successor["publication_authorized"] is False
    if retry:
        assert successor["launch"] == RETRY_LAUNCH
    return fit, scope, source["terminal"], predecessor, successor["private_output"]


def check_live_fit(fit):
    assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 90
    for unit, saved in fit["owners"].items():
        current = properties(unit)
        assert all(value == saved["systemd"][name] for name, value in current.items()), unit
        assert ticks(current["MainPID"]) == saved["process_start_ticks"], unit
    for guard in fit["periodic_guards"].values():
        raw = subprocess.check_output(
            ["/usr/bin/systemctl", "show", guard["timer"], "-p", "ActiveState,InvocationID,Unit"],
            text=True, timeout=12,
        )
        assert dict(line.split("=", 1) for line in raw.splitlines()) == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }
    free = os.statvfs(SITE)
    capacity = fit["capacity"]
    assert SITE.stat().st_dev == STATE.parent.stat().st_dev == fit["filesystem_device"]
    assert free.f_bavail * free.f_frsize >= capacity["required_disk_bytes"]
    memory = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                  if line.startswith("MemAvailable:"))
    assert int(memory) * 1024 >= capacity["required_remaining_memory_bytes"]


def launch(reference):
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit, scope, _, prior, current = checked_scope(reference)
        admission = dict(
            schema="foundation-epoch231-99819190-overlap-admission-v1", roster=reference,
            unit=UNIT, memory_bytes=MEMORY, disk_bytes=DISK, binary=scope["binary"],
            terminal=scope["terminal"], source_qualification=scope["source_qualification"],
            publication_authorized=False,
        )
        if STATE.exists():
            assert bound(binding(STATE / "admission.json")) == admission
            if (STATE / "launch.json").exists():
                return binding(STATE / "launch.json")
            assert properties(UNIT)["ActiveState"] == "active", "Reconcile the existing admission"
        else:
            check_live_fit(fit)
            assert properties(UNIT)["ActiveState"] == "inactive"
            STATE.mkdir(mode=0o700)
            record(STATE, "admission.json", admission)
            settings = [
                "Type=exec", "User=root", "UMask=0077", "Restart=no", "KillMode=control-group",
                f"MemoryMax={MEMORY}", "MemorySwapMax=0", f"AllowedCPUs={CPUS}", f"CPUAffinity={CPUS}",
                "CPUQuota=200%", "TasksMax=64", "LimitFSIZE=8M", "RuntimeMaxSec=1800", "TimeoutStopSec=30",
                "NoNewPrivileges=yes", "ProtectControlGroups=yes", "ProtectSystem=strict",
                "ProtectHome=read-only", "PrivateNetwork=yes", "PrivateTmp=yes",
                "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_FOWNER", f"ReadWritePaths={STATE}",
                f"StandardOutput=append:{STATE / 'result.json'}",
                f"OnSuccess={FINISH}",
            ]
            for assets in (prior, current):
                settings.extend(f"BindReadOnlyPaths={assets[key]['path']}" for key in ("archive", "manifest"))
            subprocess.run(
                ["/usr/bin/systemd-run", "--quiet", "--no-block", f"--unit={UNIT}",
                 *(f"--property={value}" for value in settings), "--setenv=RUST_MIN_STACK=67108864",
                 *scope["argv"]], check=True, timeout=18,
            )
        deadline = time.monotonic() + 12
        while True:
            owner = properties(UNIT)
            pid = owner["MainPID"]
            proc = Path("/proc") / pid
            if owner["ActiveState"] == "active" and (proc / "exe").resolve() == Path(scope["binary"]["path"]):
                break
            assert time.monotonic() < deadline, "Epoch 231 overlap process identity was not observed"
            time.sleep(0.2)
        assert owner["AllowedCPUs"] == CPUS and owner["MemoryMax"] == str(MEMORY) and owner["MemorySwapMax"] == "0"
        assert re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
        started = ticks(pid)
        assert (proc / "cmdline").read_bytes() == b"\0".join(map(os.fsencode, scope["argv"])) + b"\0"
        assert ticks(pid) == started
        return record(STATE, "launch.json", dict(
            schema="foundation-epoch231-99819190-overlap-launch-v1", owner=owner,
            admission=binding(STATE / "admission.json"), process_start_ticks=started,
            publication_authorized=False,
        ))


def dispatch(roster=ROSTER, sha256=ROSTER_SHA256):
    assert binding(roster)["sha256"] == sha256
    deadline = time.monotonic() + 90
    while True:
        if STATE.exists():
            admission = bound(binding(STATE / "admission.json"))
            return launch(admission["roster"])
        destination = BASE / f"horizon262-foundation-roster-231-99819190-overlap-{time.time_ns()}"
        result = subprocess.run(
            [roster, destination, "--verify231-99819190-overlap-quote"],
            capture_output=True, text=True, timeout=55,
        )
        if result.returncode == 0:
            quote = json.loads(result.stdout)
            assert quote == binding(destination / "roster.json")
            try:
                return launch(quote)
            except BlockingIOError:
                pass
        elif "Foundation cadence lock is busy" not in result.stderr:
            raise RuntimeError(f"Epoch 231 overlap admission blocked at {destination}: {result.stderr.strip()}")
        if time.monotonic() >= deadline:
            raise RuntimeError("Epoch 231 overlap could not acquire the Foundation cadence lock")
        time.sleep(2)


def finish():
    launch_ref = binding(STATE / "launch.json")
    launched = bound(launch_ref)
    admission = bound(launched["admission"])
    _, scope, predecessor, prior, current = checked_scope(admission["roster"])
    invocation = launched["owner"]["InvocationID"]
    owner = properties(UNIT)
    assert owner["ActiveState"] == "inactive" and owner["MainPID"] == "0" and owner["ControlGroup"] == ""
    assert owner["InvocationID"] in ("", invocation)
    exit_receipt = json.loads(subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={UNIT}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS_MESSAGE}"], timeout=12,
    ))
    assert exit_receipt["MESSAGE"] == f"{UNIT}: Deactivated successfully."
    result_path = STATE / "result.json"
    result_ref = binding(result_path)
    result = bound(result_ref)
    assert result["schema"] == "foundation-epoch231-99819190-private-overlap-v1" and result["epoch"] == 231
    assert result["predecessor"] == predecessor and result["successor"] == scope["terminal"]
    assert result["predecessor_archive"] == prior["archive"] and result["successor_archive"] == current["archive"]
    assert (result["first"], result["last"], result["positions"]) == (99_803_090, 99_811_168, 8079)
    assert result["successor_invocation"] == bound(scope["terminal"])["invocation_id"]
    assert result["publication_authorized"] is False
    assert re.fullmatch("[0-9a-f]{64}", result["normalized_sha256"])
    with result_path.open("rb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    return record(STATE, "completion.json", dict(
        schema="foundation-epoch231-99819190-overlap-completion-v1", launch=launch_ref,
        result=result_ref, invocation_id=invocation, pid1_success_cursor=exit_receipt["__CURSOR"],
        compared_slots=result["positions"], normalized_sha256=result["normalized_sha256"],
        original_epoch_root_still_required=True, publication_authorized=False,
    ))


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    if sys.argv[1:] == ["--finish"]:
        outcome = finish()
    elif sys.argv[1:] == ["--dispatch"]:
        outcome = dispatch()
    elif len(sys.argv) == 3 and sys.argv[1] == "--dispatch-retry":
        roster_sha256 = sys.argv[2]
        assert re.fullmatch("[0-9a-f]{64}", roster_sha256)
        outcome = dispatch(RETRY_ROSTER, roster_sha256)
    else:
        path, sha256 = sys.argv[1:]
        assert Path(path).parent.parent == BASE and Path(path).name == "roster.json"
        assert re.fullmatch("[0-9a-f]{64}", sha256)
        outcome = launch({"path": path, "sha256": sha256})
    print(json.dumps(outcome, sort_keys=True))
