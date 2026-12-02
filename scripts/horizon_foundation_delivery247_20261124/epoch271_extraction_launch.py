"""Launch bounded private extraction from the verified epoch 271 codec replay."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon271-extraction-production-v1"
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"
UNIT = "foundation-271-private-prefix-extraction-v1.service"
CODEC_QUOTE_UNIT = "foundation-271-codec-extraction-quote-v1.service"
CODEC_APPLY_UNIT = "foundation-271-codec-extraction-apply-v1.service"
QUOTE_MEMORY = 512 << 20
FIT_MAX_AGE = 120
IMAGE = BASE / "horizon271-private-tail-v3-extractor-v1/jetstreamer-epoch271-prefix-extract"
OUTPUT = Path("/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output")
CPUS = "40-47"
NATIVE_QUOTE_CPUS = "40 41 42 43 44 45 46 47"
MEMORY = 128 << 30
RECEIPTS = 256 << 20
OWNER = "Id,ActiveState,MainPID,InvocationID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
SOURCE_PROGRESS = re.compile(
    rb"operation=segment_source_validation epoch=271 phase=[a-z_]+"
    rb" timestamp_unix_millis=\d+ elapsed_millis=\d+ decoded_buckets=\d+ decoded_slots=\d+"
    rb" last_progress_millis=\d+ since_progress_millis=\d+ observational_only=true\n"
)


def properties(unit, fields=OWNER):
    data = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", fields], text=True)
    return dict(line.split("=", 1) for line in data.splitlines())


def binding(path):
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def sealed(reference):
    path = Path(reference["path"])
    assert path.resolve(strict=True) == path, f"non-canonical receipt: {path}"
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
        assert not info.st_mode & 0o222 and info.st_size <= 8 << 20
        raw = stream.read((8 << 20) + 1)
    after = path.lstat()
    assert os.path.samestat(info, after) and info.st_ctime_ns == after.st_ctime_ns
    assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
    return json.loads(raw)


def record(name, payload):
    path = STATE / name
    pending = path.with_suffix(".pending")
    with pending.open("x") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2)
        stream.write("\n")
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(pending, path)
    pending.unlink()
    sync_directory(STATE)
    return binding(path)


def sync_directory(path):
    directory = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def scope_for(reference):
    fit = sealed(reference)
    assert fit["schema"] == "foundation-epoch271-private-extraction-roster-v1" and fit["epoch"] == 271
    assert fit["admission_issued"] is False
    scope = fit["epoch271_extraction_quote"]
    cap, floor = scope["output_cap_bytes"], scope["minimum_free_bytes"]
    capacity = fit["capacity"]
    assert capacity["fits"] is True
    assert capacity["cpus"] in (NATIVE_QUOTE_CPUS, CPUS), "extraction fit CPU group differs"
    controller = fit["controller"]
    if controller is not None:
        assert controller["Id"] == CODEC_QUOTE_UNIT and controller["Type"] == "exec"
        assert controller["ActiveState"] == "active" and controller["SubState"] == "running"
        assert re.fullmatch("[0-9a-f]{32}", controller["InvocationID"])
        assert int(controller["MainPID"]) > 1 and controller["Job"] == ""
        assert controller["ControlGroup"] == f"/system.slice/{CODEC_QUOTE_UNIT}"
        assert controller["AllowedCPUs"] == "104"
        assert controller["MemoryMax"] == str(QUOTE_MEMORY) and controller["MemorySwapMax"] == "0"
        assert CODEC_QUOTE_UNIT not in fit["owners"]
    quote_memory = QUOTE_MEMORY if controller is not None else 0
    assert capacity["candidate_total_memory_bytes"] == MEMORY + quote_memory
    assert capacity["candidate_disk_bytes"] == cap + RECEIPTS
    assert capacity["required_disk_bytes"] == floor + cap
    assert floor == capacity["protected_existing_disk_bytes"] + RECEIPTS
    assert scope["cpus"] == CPUS and scope["uid"] == 1000
    assert scope["memory_max_bytes"] == MEMORY and scope["receipt_scratch_maximum_bytes"] == RECEIPTS
    assert scope["first_slot"] == 117_072_000 and scope["last_slot"] == 117_503_999
    assert scope["output_path"] == str(OUTPUT / "epoch-271.jet")
    image = IMAGE.lstat()
    assert IMAGE.resolve() == IMAGE and stat.S_ISREG(image.st_mode) and image.st_uid == 0
    assert not image.st_mode & 0o222
    assert scope["unit"] == UNIT and scope["extractor"] == binding(IMAGE)
    assert scope["archive_input_copy_bytes"] == 0 and scope["publication_authorized"] is False
    assert scope["admission_issued"] is False
    assert scope["archive"]["path"] == str(OUTPUT / "epoch-271-with-verification-tail.jet")
    assert scope["manifest"]["path"] == scope["archive"]["path"] + ".segment.json"
    assert scope["argv"] == [str(IMAGE), "--tail-v3", scope["manifest"]["sha256"],
                            "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d",
                            str(cap), str(floor)]
    return fit, scope


def service_settings(output, sources, result, cap):
    return [
        "Type=exec", "User=1000", "Group=1000", "UMask=0077",
        "Restart=no", "KillMode=control-group", "Delegate=no",
        f"AllowedCPUs={CPUS}", f"CPUAffinity={CPUS}", "CPUQuota=800%",
        f"MemoryHigh={MEMORY}", f"MemoryMax={MEMORY}", "MemorySwapMax=0", "TasksMax=256",
        f"LimitFSIZE={cap}", "RuntimeMaxSec=24h", "TimeoutStopSec=30",
        "NoNewPrivileges=yes", "ProtectControlGroups=yes", "ProtectSystem=strict",
        "ProtectHome=read-only", "PrivateNetwork=yes", "PrivateTmp=yes",
        "RestrictAddressFamilies=AF_UNIX", "CapabilityBoundingSet=",
        "UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY "
        "HORIZON_PUBLIC_BASE_URL AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN",
        f"ReadWritePaths={output}", f"StandardOutput=append:{result}",
        *(f"BindReadOnlyPaths={source}" for source in sources),
    ]


def source_match(source):
    path = Path(source["path"])
    info = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(info.st_mode)
    assert info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o400 and info.st_nlink == 1
    assert source["identity"] == {
        "device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
        "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns,
    }, f"frozen source changed: {path}"


def ticks(pid):
    return int(Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()[19])


def drained(owner):
    return (owner["ActiveState"] in ("inactive", "failed") and owner["MainPID"] == "0"
            and owner["ControlGroup"] == "" and owner["Job"] == "")


def successful_exit(unit, invocation):
    raw = subprocess.check_output([
        "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        f"UNIT={unit}", f"INVOCATION_ID={invocation}", "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
    ])
    event = json.loads(raw)
    assert event["MESSAGE"] == f"{unit}: Deactivated successfully."
    return event


def codec_event(path):
    assert path.parent.parent == BASE and path.name == "roster.json"
    assert re.fullmatch(r"horizon262-foundation-roster-271-codec-extraction-[0-9a-f]{32}",
                        path.parent.name)
    # Only a closed quote can be consumed. The receipt is written directly,
    # so a live quote process may still be writing or syncing it.
    deadline = time.monotonic() + 15
    while True:
        owner = properties(CODEC_QUOTE_UNIT, OWNER + ",Job")
        if drained(owner):
            assert owner["ActiveState"] == "inactive", "epoch 271 quote controller failed"
            break
        assert time.monotonic() < deadline, "epoch 271 quote controller has not drained"
        time.sleep(0.2)
    reference = binding(path)
    fit = sealed(reference)
    assert fit["controller"] is not None, "epoch 271 codec event requires the native quote controller"
    capacity = fit["capacity"]
    assert capacity["fits"] is True, (
        f"epoch 271 extraction shortfall: HOME {capacity['disk_shortfall_bytes']} bytes, "
        f"RAM {capacity['memory_shortfall_bytes']} bytes"
    )
    # A concurrent cadence may take the lock after the quote exits. Retry
    # only that lock acquisition, within the original fit age.
    return launch(reference, wait_for_lock=True)


def verify_owner_census(fit):
    active = subprocess.check_output([
        "/usr/bin/systemctl", "list-units", "--type=service", "--state=running,activating",
        "--plain", "--no-legend", "--no-pager",
    ], text=True)
    guard_services = {row["unit"] for row in fit["periodic_guards"].values()}
    excluded = guard_services | {CODEC_APPLY_UNIT}
    units = (line.split()[0] for line in active.splitlines() if line.strip())
    observed = {unit for unit in units
                if unit.startswith(("foundation-", "horizon-", "jetstreamer-", "archive-"))}
    assert observed - excluded == set(fit["owners"]), (
        f"epoch 271 extraction owner census changed: {(observed - excluded) ^ set(fit['owners'])}"
    )
    for guard in fit["periodic_guards"].values():
        timer = properties(guard["timer"], "ActiveState,InvocationID,Unit")
        assert timer == {"ActiveState": "active", "InvocationID": guard["timer_invocation_id"],
                         "Unit": guard["unit"]}, f"epoch 271 peer guard changed: {guard['timer']}"


def register(reference, scope):
    for _ in range(60):
        owner = properties(UNIT, OWNER + ",LimitFSIZE,User,Job")
        pid = owner["MainPID"]
        process = Path(f"/proc/{pid}")
        if owner["ActiveState"] == "active" and pid != "0" and process.joinpath("exe").resolve() == IMAGE:
            break
        time.sleep(0.2)
    else:
        raise RuntimeError("reconcile epoch 271 extraction launch intent and systemd journal")
    assert owner["User"] == "1000" and owner["AllowedCPUs"] == CPUS
    assert owner["MemoryMax"] == str(MEMORY) and owner["MemorySwapMax"] == "0"
    assert owner["LimitFSIZE"] == str(scope["output_cap_bytes"]) and not owner["Job"]
    assert re.fullmatch("[0-9a-f]{32}", owner["InvocationID"])
    start = ticks(pid)
    assert process.joinpath("cmdline").read_bytes() == b"\0".join(map(os.fsencode, scope["argv"])) + b"\0"
    kernel = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/")
    for key, value in (("memory.max", str(MEMORY)), ("memory.swap.max", "0"),
                       ("cpuset.cpus.effective", CPUS)):
        assert kernel.joinpath(key).read_text().strip() == value
    assert ticks(pid) == start and owner == properties(UNIT, OWNER + ",LimitFSIZE,User,Job")
    return record("launch.json", {
        "schema": "foundation-epoch271-extraction-launch-v1", "roster": reference,
        "owner": owner, "process_start_ticks": start, "publication_authorized": False,
    })


def launch(reference, *, wait_for_lock=False):
    fit, scope = scope_for(reference)
    intent = {"schema": "foundation-epoch271-extraction-intent-v1", "roster": reference}
    with LOCK.open("rb") as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not wait_for_lock:
                    raise
                assert 0 <= time.time() - fit["recorded_unix_seconds"] <= FIT_MAX_AGE, (
                    "epoch 271 extraction fit expired waiting for the cadence lock"
                )
                time.sleep(0.2)
        if STATE.exists():
            assert STATE.resolve() == STATE and STATE.stat().st_uid == 0
            assert stat.S_IMODE(STATE.stat().st_mode) == 0o700
            assert sealed(binding(STATE / "intent.json")) == intent
            if (STATE / "launch.json").exists():
                return binding(STATE / "launch.json")
            assert properties(UNIT)["ActiveState"] == "active", "reconcile the recorded launch before retry"
        else:
            assert 0 <= time.time() - fit["recorded_unix_seconds"] <= FIT_MAX_AGE, "stale extraction fit"
            assert drained(properties(UNIT, OWNER + ",Job"))
            controller = fit["controller"]
            if controller is not None:
                owner = properties(CODEC_QUOTE_UNIT, OWNER + ",Job")
                invocation = controller["InvocationID"]
                assert (
                    owner["ActiveState"] == "inactive"
                    and drained(owner)
                    and owner["InvocationID"] in ("", invocation)
                ), "quote controller still active or changed"
                successful_exit(CODEC_QUOTE_UNIT, invocation)
            if wait_for_lock:
                verify_owner_census(fit)
            for name, previous in fit["owners"].items():
                current = properties(name)
                assert all(current[key] == previous["systemd"][key] for key in current), name
                assert ticks(current["MainPID"]) == previous["process_start_ticks"], name
            assert not os.path.lexists(scope["output_path"]), "reconcile the existing private output"
            custody = sealed(scope["source_custody"])
            assert custody["terminal"] == scope["terminal"]
            assert custody["sources"] == [scope["archive"], scope["manifest"]]
            sealed(scope["terminal"])
            for key in ("archive", "manifest"):
                source_match(scope[key])
            assert binding(Path(scope["manifest"]["path"]))["sha256"] == scope["manifest"]["sha256"]
            assert OUTPUT.stat().st_dev == fit["filesystem_device"]
            free = os.statvfs(OUTPUT)
            assert free.f_bavail * free.f_frsize >= fit["capacity"]["required_disk_bytes"]
            available = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                             if line.startswith("MemAvailable:"))
            assert int(available) * 1024 >= fit["capacity"]["required_remaining_memory_bytes"]
            STATE.mkdir(mode=0o700)
            sync_directory(STATE.parent)
            record("intent.json", intent)
            sources = [scope[key]["path"] for key in ("archive", "manifest")]
            settings = service_settings(OUTPUT, sources, STATE / "result.json", scope["output_cap_bytes"])
            subprocess.run(
                ["/usr/bin/systemd-run", "--quiet", "--no-block", f"--unit={UNIT}",
                 *(f"--property={value}" for value in settings), "--", *scope["argv"]],
                check=True,
            )
        return register(reference, scope)


def extraction_result(raw):
    offset = 0
    while match := SOURCE_PROGRESS.match(raw, offset):
        offset = match.end()
    return json.loads(raw[offset:]), offset != 0


def finish():
    completion = STATE / "completion.json"
    if completion.exists():
        reference = binding(completion)
        sealed(reference)
        return reference
    launch_ref = binding(STATE / "launch.json")
    launched = sealed(launch_ref)
    _, scope = scope_for(launched["roster"])
    owner = properties(UNIT, OWNER + ",Job")
    invocation = launched["owner"]["InvocationID"]
    assert drained(owner) and owner["InvocationID"] in ("", invocation)
    exit_record = successful_exit(UNIT, invocation)
    result_path = STATE / "result.json"
    with os.fdopen(os.open(result_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        facts = os.fstat(stream.fileno())
        assert stat.S_ISREG(facts.st_mode) and facts.st_uid == 0 and facts.st_nlink == 1
        assert 0 < facts.st_size <= 8 << 20
        raw = stream.read((8 << 20) + 1)
    assert len(raw) == facts.st_size
    result, combined = extraction_result(raw)
    assert result["schema"] == "horizon-epoch271-private-prefix-extraction-v1" and result["epoch"] == 271
    assert result["first_slot"] == scope["first_slot"] and result["slot_count"] == 432_000
    assert result["private_verification_tail_slots"] == 11_825
    assert result["source_sha256"] == scope["archive"]["sha256"]
    assert result["source_manifest_sha256"] == scope["manifest"]["sha256"]
    assert result["candidate"] == scope["output_path"]
    assert result["independent_candidate_reread_passed"] is True
    assert result["current_plugin_verification_passed"] is False and result["publication_authorized"] is False
    candidate = Path(result["candidate"])
    info = candidate.lstat()
    assert candidate.resolve() == candidate and stat.S_ISREG(info.st_mode)
    assert info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o400 and info.st_nlink == 1
    assert info.st_dev == scope["archive"]["identity"]["device"]
    assert 0 < info.st_size == result["candidate_bytes"] <= scope["output_cap_bytes"]
    assert re.fullmatch("[0-9a-f]{64}", result["candidate_sha256"])
    with os.fdopen(os.open(result_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        current = os.fstat(stream.fileno())
        assert os.path.samestat(facts, current) and facts.st_ctime_ns == current.st_ctime_ns
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    transcript = binding(result_path)
    assert transcript["sha256"] == hashlib.sha256(raw).hexdigest()
    result_ref = transcript
    if combined:
        path = STATE / "result-payload.json"
        result_ref = binding(path) if path.exists() else record(path.name, result)
    assert sealed(result_ref) == result
    return record("completion.json", {
        "schema": "foundation-epoch271-extraction-completion-v1", "launch": launch_ref,
        "result": result_ref, "invocation_id": invocation, "pid1_success_cursor": exit_record["__CURSOR"],
        **({"result_transcript": transcript} if combined else {}),
        "candidate": {"path": str(candidate), "sha256": result["candidate_sha256"], "bytes": info.st_size,
                      "device": info.st_dev, "inode": info.st_ino, "ctime_ns": info.st_ctime_ns},
        "verified_slots": result["slot_count"], "current_reader_required": True,
        "publication_authorized": False,
    })


if __name__ == "__main__":
    if not __debug__ or os.geteuid() != 0:
        raise SystemExit("the launcher requires root and enabled assertions")
    os.umask(0o077)
    if sys.argv[1:] == ["--finish"]:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            print(json.dumps(finish()))
    elif len(sys.argv) == 3 and sys.argv[1] == "--codec-event":
        print(json.dumps(codec_event(Path(sys.argv[2]))))
    else:
        _, path, sha = sys.argv
        path = Path(path)
        assert path.parent.parent == BASE and path.name == "roster.json"
        assert re.fullmatch("[0-9a-f]{64}", sha)
        print(json.dumps(launch({"path": str(path), "sha256": sha})))
