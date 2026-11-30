"""Launch and collect the private comparison after the epoch 266 extension drains."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon266-extension-overlap-production-v1"
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"
UNIT = "foundation-266-extension-overlap-v1.service"
IMAGE = BASE / "horizon266-window-115008107-extension-fleet-v1/horizon266-overlap-compare"
MEMORY = 2 << 30
OWNER = "Id,ActiveState,MainPID,InvocationID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def binding(path):
    return {"path": str(path), "sha256": digest(path)}


def bound(reference):
    path = Path(reference["path"])
    assert path.resolve(strict=True) == path
    metadata = path.lstat()
    assert metadata.st_uid == 0 and not metadata.st_mode & 0o022 and metadata.st_nlink == 1
    assert metadata.st_size <= 8 << 20
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    return json.loads(raw)


def record(name, body):
    path = STATE / name
    if path.exists():
        assert bound(binding(path)) == body
        return binding(path)
    temporary = path.with_suffix(".pending")
    with temporary.open("x") as stream:
        json.dump(body, stream, sort_keys=True, indent=2)
        stream.write("\n")
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(temporary, path)
    temporary.unlink()
    directory = os.open(STATE, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return binding(path)


def properties(unit):
    output = subprocess.check_output(
        ["/usr/bin/systemctl", "show", unit, "-p", OWNER], text=True
    )
    return dict(line.split("=", 1) for line in output.splitlines())


def ticks(pid):
    return int(Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()[19])


def scope_for(reference):
    fit = bound(reference)
    assert fit["schema"] == "foundation-epoch266-extension-overlap-roster-v1" and fit["epoch"] == 266
    scope = fit["epoch266_extension_overlap_quote"]
    capacity = fit["capacity"]
    assert capacity["fits"] is True and capacity["cpus"] == "9"
    assert capacity["candidate_total_memory_bytes"] == MEMORY
    assert capacity["candidate_disk_bytes"] == scope["receipt_bytes"]
    assert (scope["first_slot"], scope["last_slot"]) == (114_988_961, 115_002_263)
    assert scope["slot_count"] == 13_303 and scope["receipt_bytes"] == 16 << 20
    assert scope["archive_copy_bytes"] == 0 and scope["publication_authorized"] is False
    assert scope["unit"] == UNIT and scope["image"] == binding(IMAGE)
    assert scope["argv"] == [str(IMAGE), "compare-266-extension-overlap", scope["extension_drain"]["sha256"]]
    return fit, scope


def launch(reference):
    fit, scope = scope_for(reference)
    admission = dict(schema="foundation-epoch266-extension-overlap-admission-v1",
                     roster=reference, publication_authorized=False)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if STATE.exists():
            assert STATE.resolve() == STATE and STATE.stat().st_uid == 0
            assert STATE.stat().st_mode & 0o777 == 0o700
            assert bound(binding(STATE / "admission.json")) == admission
            if (STATE / "launch.json").exists():
                return binding(STATE / "launch.json")
            # A previously queued invocation can be registered after interruption.
            assert properties(UNIT)["ActiveState"] == "active", "reconcile the recorded launch before retry"
        else:
            assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 120
            assert properties(UNIT)["ActiveState"] == "inactive"
            for name, saved in fit["owners"].items():
                current = properties(name)
                assert all(current[k] == saved["systemd"][k] for k in current)
                assert ticks(current["MainPID"]) == saved["process_start_ticks"]
            free = os.statvfs("/home/sol")
            assert free.f_bavail * free.f_frsize >= fit["capacity"]["required_disk_bytes"]
            available = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                             if line.startswith("MemAvailable:"))
            assert int(available) * 1024 >= fit["capacity"]["required_remaining_memory_bytes"]
            for key in ("extension_drain", "bridge_drain"):
                bound(scope[key])
            STATE.mkdir(mode=0o700)
            record("admission.json", admission)
            settings = [
                "Type=exec", "User=root", "Group=root", "UMask=0077", "Restart=no",
                "KillMode=control-group", "MemorySwapMax=0", f"MemoryMax={MEMORY}",
                "AllowedCPUs=9", "CPUAffinity=9", "CPUQuota=100%", "TasksMax=64",
                "LimitFSIZE=8M", "RuntimeMaxSec=5400", "TimeoutStopSec=30",
                "NoNewPrivileges=yes", "ProtectControlGroups=yes",
                "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                "PrivateTmp=yes", "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_FOWNER",
                f"ReadWritePaths={STATE}", f"StandardOutput=append:{STATE / 'result.json'}",
            ]
            for key in ("bridge_archive", "extension_archive", "bridge_manifest", "extension_manifest"):
                settings.append(f"BindReadOnlyPaths={scope[key]['path']}")
            subprocess.run(
                ["/usr/bin/systemd-run", "--quiet", "--no-block", f"--unit={UNIT}",
                 *(f"--property={value}" for value in settings), *scope["argv"]],
                check=True,
            )
        for _ in range(60):
            owner = properties(UNIT)
            pid = owner["MainPID"]
            if owner["ActiveState"] == "active" and pid != "0":
                process = Path(f"/proc/{pid}")
                if process.joinpath("exe").resolve() == IMAGE:
                    break
            time.sleep(0.2)
        else:
            raise RuntimeError("epoch 266 comparison startup is recorded but its owner could not be bound")
        assert owner["AllowedCPUs"] == "9" and owner["MemoryMax"] == str(MEMORY)
        assert owner["MemorySwapMax"] == "0" and re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
        assert process.joinpath("cmdline").read_bytes() == b"\0".join(map(os.fsencode, scope["argv"])) + b"\0"
        return record("launch.json", dict(
            schema="foundation-epoch266-extension-overlap-launch-v1",
            roster=reference, owner=owner, process_start_ticks=ticks(pid), publication_authorized=False,
        ))


def finish():
    launch_ref = binding(STATE / "launch.json")
    recorded = bound(launch_ref)
    _, scope = scope_for(recorded["roster"])
    owner = properties(UNIT)
    invocation = recorded["owner"]["InvocationID"]
    assert owner["ActiveState"] == "inactive" and owner["MainPID"] == "0" and owner["ControlGroup"] == ""
    assert owner["InvocationID"] in ("", invocation)
    raw = subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={UNIT}", f"INVOCATION_ID={invocation}", "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"]
    )
    exit_receipt = json.loads(raw)
    assert exit_receipt["MESSAGE"] == f"{UNIT}: Deactivated successfully."
    result = binding(STATE / "result.json")
    verified = bound(result)
    assert verified["schema"] == "foundation-epoch266-retained-bootstrap-extension-overlap-v1"
    assert verified["epoch"] == 266 and verified["slot_count"] == 13_303
    assert all(verified[key] == scope[key] for key in (
        "first_slot", "last_slot", "extension_drain", "bridge_drain", "extension_archive", "bridge_archive"
    ))
    assert re.fullmatch("[0-9a-f]{64}", verified["normalized_sha256"]) and verified["publication_authorized"] is False
    with Path(result["path"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == result["sha256"]
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    return record("completion.json", dict(
        schema="foundation-epoch266-retained-bootstrap-extension-overlap-completion-v1",
        launch=launch_ref, result=result, invocation_id=invocation, compared_slots=13_303,
        normalized_sha256=verified["normalized_sha256"], pid1_success_cursor=exit_receipt["__CURSOR"],
        original_epoch_root_still_required=True, publication_authorized=False,
    ))


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["--finish"]:
        print(json.dumps(finish()))
    else:
        _, path, sha = sys.argv
        path = Path(path)
        assert path.parent.parent == BASE and path.name == "roster.json"
        assert re.fullmatch("[0-9a-f]{64}", sha)
        print(json.dumps(launch({"path": str(path), "sha256": sha})))
