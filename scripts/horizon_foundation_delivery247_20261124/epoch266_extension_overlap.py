"""Launch and collect the private comparison after the epoch 266 extension drains."""

from dataclasses import dataclass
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
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"
MEMORY = 2 << 30
OWNER = "Id,ActiveState,MainPID,InvocationID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"


@dataclass(frozen=True)
class Comparison:
    state: Path
    unit: str
    image: Path
    command: str
    last_slot: int
    drain_keys: tuple[str, str]
    archive_keys: tuple[str, str]
    manifest_keys: tuple[str, str]
    result_schema: str
    completion_schema: str
    memory_bytes: int = MEMORY
    runtime_seconds: int = 5400
    finish_unit: str | None = None

    @property
    def slot_count(self):
        return self.last_slot - 114_988_960


PREVIOUS = Comparison(
    state=BASE / "horizon266-extension-overlap-production-v1",
    unit="foundation-266-extension-overlap-v1.service",
    image=BASE / "horizon266-window-115008107-extension-fleet-v1/horizon266-overlap-compare",
    command="compare-266-extension-overlap",
    last_slot=115_002_263,
    drain_keys=("bridge_drain", "extension_drain"),
    archive_keys=("bridge_archive", "extension_archive"),
    manifest_keys=("bridge_manifest", "extension_manifest"),
    result_schema="foundation-epoch266-retained-bootstrap-extension-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-extension-overlap-completion-v1",
)
WINDOW_115013869 = Comparison(
    state=BASE / "horizon266-window-115013869-overlap-production-v1",
    unit="foundation-266-115013869-overlap-v1.service",
    image=BASE / "horizon266-window-115013869-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115013869-overlap",
    last_slot=115_008_107,
    drain_keys=("previous_drain", "current_drain"),
    archive_keys=("previous_archive", "current_archive"),
    manifest_keys=("previous_manifest", "current_manifest"),
    result_schema="foundation-epoch266-retained-bootstrap-115013869-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115013869-overlap-completion-v1",
)
WINDOW_115021104 = Comparison(
    state=BASE / "horizon266-window-115021104-overlap-production-v1",
    unit="foundation-266-115021104-overlap-v1.service",
    image=BASE / "horizon266-window-115021104-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115021104-overlap",
    last_slot=115_013_869,
    drain_keys=WINDOW_115013869.drain_keys,
    archive_keys=WINDOW_115013869.archive_keys,
    manifest_keys=WINDOW_115013869.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115021104-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115021104-overlap-completion-v1",
    memory_bytes=3 << 30,
)

WINDOW_115028054 = Comparison(
    state=BASE / "horizon266-window-115028054-overlap-production-v1",
    unit="foundation-266-115028054-overlap-v1.service",
    image=BASE / "horizon266-window-115028054-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115028054-overlap",
    last_slot=115_021_104,
    drain_keys=WINDOW_115021104.drain_keys,
    archive_keys=WINDOW_115021104.archive_keys,
    manifest_keys=WINDOW_115021104.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115028054-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115028054-overlap-completion-v1",
    memory_bytes=4 << 30,
)

WINDOW_115034707 = Comparison(
    state=BASE / "horizon266-window-115034707-overlap-production-v1",
    unit="foundation-266-115034707-overlap-v1.service",
    image=BASE / "horizon266-window-115034707-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115034707-overlap",
    last_slot=115_028_054,
    drain_keys=WINDOW_115028054.drain_keys,
    archive_keys=WINDOW_115028054.archive_keys,
    manifest_keys=WINDOW_115028054.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115034707-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115034707-overlap-completion-v1",
    memory_bytes=4 << 30,
)


WINDOW_115040225 = Comparison(
    state=BASE / "horizon266-window-115040225-overlap-production-v1",
    unit="foundation-266-115040225-overlap-v1.service",
    image=BASE / "horizon266-window-115040225-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115040225-overlap",
    last_slot=115_034_707,
    drain_keys=WINDOW_115034707.drain_keys,
    archive_keys=WINDOW_115034707.archive_keys,
    manifest_keys=WINDOW_115034707.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115040225-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115040225-overlap-completion-v1",
    memory_bytes=4 << 30,
)

WINDOW_115046201 = Comparison(
    state=BASE / "horizon266-window-115046201-overlap-production-v1",
    unit="foundation-266-115046201-overlap-v1.service",
    image=BASE / "horizon266-window-115046201-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115046201-overlap",
    last_slot=115_040_225,
    drain_keys=WINDOW_115040225.drain_keys,
    archive_keys=WINDOW_115040225.archive_keys,
    manifest_keys=WINDOW_115040225.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115046201-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115046201-overlap-completion-v1",
    memory_bytes=5 << 30,
    runtime_seconds=9000,
)


WINDOW_115057217 = Comparison(
    state=BASE / "horizon266-window-115057217-overlap-production-v1",
    unit="foundation-266-115057217-overlap-v1.service",
    image=BASE / "horizon229-98978468-overlap-build-v1/output/horizon266-overlap-compare",
    command="compare-266-115057217-overlap",
    last_slot=115_052_244,
    drain_keys=WINDOW_115046201.drain_keys,
    archive_keys=WINDOW_115046201.archive_keys,
    manifest_keys=WINDOW_115046201.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115057217-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115057217-overlap-completion-v1",
    memory_bytes=8 << 30,
    runtime_seconds=10_800,
    finish_unit="qa-266-115057217-overlap-finish-v1.service",
)


WINDOW_115063169 = Comparison(
    state=BASE / "horizon266-window-115063169-overlap-production-v1",
    unit="foundation-266-115063169-overlap-v1.service",
    image=BASE / "horizon266-window-115063169-overlap-tools-v1/horizon266-overlap-compare",
    command="compare-266-115063169-overlap",
    last_slot=115_057_217,
    drain_keys=WINDOW_115046201.drain_keys,
    archive_keys=WINDOW_115046201.archive_keys,
    manifest_keys=WINDOW_115046201.manifest_keys,
    result_schema="foundation-epoch266-retained-bootstrap-115063169-overlap-v1",
    completion_schema="foundation-epoch266-retained-bootstrap-115063169-overlap-completion-v1",
    memory_bytes=8 << 30,
    runtime_seconds=10_800,
    finish_unit="qa-266-115063169-overlap-finish-v1.service",
)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def binding(path):
    return {"path": str(path), "sha256": digest(path)}


def bound(reference, *, maximum_bytes=8 << 20):
    path = Path(reference["path"])
    assert path.resolve(strict=True) == path
    metadata = path.lstat()
    assert metadata.st_uid == 0 and not metadata.st_mode & 0o022 and metadata.st_nlink == 1
    assert metadata.st_size <= maximum_bytes
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    return json.loads(raw)


def record(state, name, body):
    path = state / name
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
    directory = os.open(state, os.O_DIRECTORY | os.O_NOFOLLOW)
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


def scope_for(reference, comparison):
    fit = bound(reference)
    assert fit["schema"] == "foundation-epoch266-extension-overlap-roster-v1" and fit["epoch"] == 266
    scope = fit["epoch266_extension_overlap_quote"]
    capacity = fit["capacity"]
    assert capacity["fits"] is True and capacity["cpus"] == "9"
    assert capacity["candidate_total_memory_bytes"] == scope["memory_max_bytes"] == comparison.memory_bytes
    assert capacity["candidate_disk_bytes"] == scope["receipt_bytes"]
    assert (scope["first_slot"], scope["last_slot"]) == (114_988_961, comparison.last_slot)
    assert scope["slot_count"] == comparison.slot_count and scope["receipt_bytes"] == 16 << 20
    assert scope["archive_copy_bytes"] == 0 and scope["publication_authorized"] is False
    assert scope["unit"] == comparison.unit and scope["image"] == binding(comparison.image)
    assert scope["argv"] == [
        str(comparison.image), comparison.command, scope[comparison.drain_keys[-1]]["sha256"],
    ]
    return fit, scope


def launch(reference, comparison):
    fit, scope = scope_for(reference, comparison)
    state = comparison.state
    unit = comparison.unit
    admission = dict(schema="foundation-epoch266-extension-overlap-admission-v1",
                     roster=reference, publication_authorized=False)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if state.exists():
            assert state.resolve() == state and state.stat().st_uid == 0
            assert state.stat().st_mode & 0o777 == 0o700
            assert bound(binding(state / "admission.json")) == admission
            if (state / "launch.json").exists():
                return binding(state / "launch.json")
            # A previously queued invocation can be registered after interruption.
            assert properties(unit)["ActiveState"] == "active", "reconcile the recorded launch before retry"
        else:
            assert 0 <= time.time() - fit["recorded_unix_seconds"] <= 120
            assert properties(unit)["ActiveState"] == "inactive"
            for name, saved in fit["owners"].items():
                current = properties(name)
                assert all(current[k] == saved["systemd"][k] for k in current)
                assert ticks(current["MainPID"]) == saved["process_start_ticks"]
            free = os.statvfs("/home/sol")
            assert free.f_bavail * free.f_frsize >= fit["capacity"]["required_disk_bytes"]
            available = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                             if line.startswith("MemAvailable:"))
            assert int(available) * 1024 >= fit["capacity"]["required_remaining_memory_bytes"]
            for key in comparison.drain_keys:
                bound(scope[key])
            state.mkdir(mode=0o700)
            record(state, "admission.json", admission)
            settings = [
                "Type=exec", "User=root", "Group=root", "UMask=0077", "Restart=no",
                "KillMode=control-group", "MemorySwapMax=0", f"MemoryMax={comparison.memory_bytes}",
                "AllowedCPUs=9", "CPUAffinity=9", "CPUQuota=100%", "TasksMax=64",
                "LimitFSIZE=8M", f"RuntimeMaxSec={comparison.runtime_seconds}", "TimeoutStopSec=30",
                "NoNewPrivileges=yes", "ProtectControlGroups=yes",
                "ProtectSystem=strict", "ProtectHome=read-only", "PrivateNetwork=yes",
                "PrivateTmp=yes", "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_FOWNER",
                f"ReadWritePaths={state}", f"StandardOutput=append:{state / 'result.json'}",
            ]
            if comparison.finish_unit:
                settings.append(f"OnSuccess={comparison.finish_unit}")
            for key in (*comparison.archive_keys, *comparison.manifest_keys):
                settings.append(f"BindReadOnlyPaths={scope[key]['path']}")
            subprocess.run(
                ["/usr/bin/systemd-run", "--quiet", "--no-block", f"--unit={unit}",
                 *(f"--property={value}" for value in settings), *scope["argv"]],
                check=True,
            )
        for _ in range(60):
            owner = properties(unit)
            pid = owner["MainPID"]
            if owner["ActiveState"] == "active" and pid != "0":
                process = Path(f"/proc/{pid}")
                if process.joinpath("exe").resolve() == comparison.image:
                    break
            time.sleep(0.2)
        else:
            raise RuntimeError("epoch 266 comparison startup is recorded but its owner could not be bound")
        assert owner["AllowedCPUs"] == "9" and owner["MemoryMax"] == str(comparison.memory_bytes)
        assert owner["MemorySwapMax"] == "0" and re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
        assert process.joinpath("cmdline").read_bytes() == b"\0".join(map(os.fsencode, scope["argv"])) + b"\0"
        return record(state, "launch.json", dict(
            schema="foundation-epoch266-extension-overlap-launch-v1",
            roster=reference, owner=owner, process_start_ticks=ticks(pid), publication_authorized=False,
        ))


def validate_result(verified, scope, comparison):
    assert verified["schema"] == comparison.result_schema and verified["epoch"] == 266
    assert verified["slot_count"] == comparison.slot_count
    assert all(verified[key] == scope[key] for key in (
        "first_slot", "last_slot", *comparison.drain_keys, *comparison.archive_keys
    ))
    assert re.fullmatch("[0-9a-f]{64}", verified["normalized_sha256"])
    assert verified["original_epoch_root_still_required"] is True
    assert verified["publication_authorized"] is False


def finish(comparison):
    state = comparison.state
    unit = comparison.unit
    launch_ref = binding(state / "launch.json")
    recorded = bound(launch_ref)
    _, scope = scope_for(recorded["roster"], comparison)
    owner = properties(unit)
    invocation = recorded["owner"]["InvocationID"]
    assert owner["ActiveState"] == "inactive" and owner["MainPID"] == "0" and owner["ControlGroup"] == ""
    assert owner["InvocationID"] in ("", invocation)
    raw = subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         f"UNIT={unit}", f"INVOCATION_ID={invocation}", "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"]
    )
    exit_receipt = json.loads(raw)
    assert exit_receipt["MESSAGE"] == f"{unit}: Deactivated successfully."
    result = binding(state / "result.json")
    verified = bound(result)
    validate_result(verified, scope, comparison)
    with Path(result["path"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == result["sha256"]
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    return record(state, "completion.json", dict(
        schema=comparison.completion_schema,
        launch=launch_ref, result=result, invocation_id=invocation, compared_slots=comparison.slot_count,
        normalized_sha256=verified["normalized_sha256"], pid1_success_cursor=exit_receipt["__CURSOR"],
        original_epoch_root_still_required=True, publication_authorized=False,
    ))


def dispatch(comparison):
    slot = 115057217 if comparison is WINDOW_115057217 else 115063169
    if (comparison.state / "launch.json").is_file():
        return binding(comparison.state / "launch.json")
    admission_path = comparison.state / "admission.json"
    if admission_path.is_file():
        return launch(bound(binding(admission_path))["roster"], comparison)
    tools = BASE / f"horizon266-window-{slot}-overlap-tools-v1"
    release = bound(binding(tools / "acceptance.json"))
    assert release["schema"] == f"foundation-epoch266-{slot}-overlap-tool-qualification-v1"
    assert release["image"] == binding(comparison.image)
    assert release["shared_positions"] == comparison.slot_count and release["publication_authorized"] is False
    roster = tools / "horizon-native262-foundation-roster"
    assert release["roster"] == binding(roster)
    root = BASE / f"horizon262-foundation-roster-266-{slot}-overlap-{time.time_ns()}"
    raw = subprocess.check_output([str(roster), str(root), f"--verify266-{slot}-overlap-quote"], timeout=90)
    quote = json.loads(raw)
    assert quote == binding(root / "roster.json")
    return launch(quote, comparison)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    args = sys.argv[1:]
    comparison = PREVIOUS
    windows = {
        "--window-115013869": WINDOW_115013869,
        "--window-115021104": WINDOW_115021104,
        "--window-115028054": WINDOW_115028054,
        "--window-115034707": WINDOW_115034707,
        "--window-115040225": WINDOW_115040225,
        "--window-115057217": WINDOW_115057217,
        "--window-115063169": WINDOW_115063169,
    }
    if args and args[0] in windows:
        comparison = windows[args.pop(0)]
    if args == ["--dispatch"] and comparison in (WINDOW_115057217, WINDOW_115063169):
        print(json.dumps(dispatch(comparison)))
    elif args == ["--finish"]:
        print(json.dumps(finish(comparison)))
    else:
        path, sha = args
        path = Path(path)
        assert path.parent.parent == BASE and path.name == "roster.json"
        assert re.fullmatch("[0-9a-f]{64}", sha)
        print(json.dumps(launch({"path": str(path), "sha256": sha}, comparison)))
