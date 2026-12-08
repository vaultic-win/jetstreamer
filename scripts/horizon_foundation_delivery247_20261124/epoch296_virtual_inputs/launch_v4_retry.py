"""Admit the private Zstd 3 epoch 296 assembly after the first writer drains."""

import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

from launch_v4_assembly import (
    BASE, CADENCE, CONTROL, CPUS, DRAIN, EVIDENCE, HOLDER, HOLDER_LAUNCH, OUTPUT_LIMIT, OWNER, RAM,
    STATE as PRIOR_STATE, UNIT as PRIOR_UNIT, assert_same_running, live_scope, props, cpu_scope, run,
)
from prepare_v4_on_drain import bound, publish, reference

UNIT = "foundation-296-v4-private-assembly-v2.service"
STATE = BASE / "horizon296-v4-private-assembly-v2"
OUTPUT = STATE / "output/epoch-296.jet"
RESULT = STATE / "output/assembly-result.json"
PRIOR_ATTEMPT = STATE / "prior-attempt.json"
HOLDER_EXTENSION = HOLDER_LAUNCH.with_name("runtime-extension.json")
COMPRESSION = {"algorithm": "zstd", "level": 3}
RUNTIME = 21_600
CADENCE_FIELDS = "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess"
CLOSURE_FIELDS = "ActiveState,MainPID,ControlGroup,Job"
STOPPED = "9d1aaa27d60140bd96365438aad20286"
SUCCEEDED = "7ad2d189f7e94e70a38c781354912448"


def manager_cursor(unit, invocation, message_id):
    row = json.loads(run(
        "journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        f"UNIT={unit}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={message_id}",
    ))
    assert row["UNIT"] == unit and row["INVOCATION_ID"] == invocation
    return row["__CURSOR"]


def stamp(path):
    md = path.lstat()
    assert path.resolve() == path and md.st_uid == 0 and stat.S_ISREG(md.st_mode)
    assert md.st_nlink == 1 and md.st_mode & 0o077 == 0
    return {
        "device": md.st_dev, "inode": md.st_ino, "length": md.st_size,
        "uid": md.st_uid, "gid": md.st_gid, "mode": stat.S_IMODE(md.st_mode), "links": md.st_nlink,
        "mtime_ns": md.st_mtime_ns, "ctime_ns": md.st_ctime_ns,
    }


def interrupted_progress(text, archive_bytes):
    previous = 0
    for line in text.splitlines():
        match = re.fullmatch(r"epoch 296 V4 assembly wrote ([0-9]+) bytes", line)
        assert match is not None, "prior writer transcript contains a result or unknown message"
        written = int(match[1])
        assert previous < written <= archive_bytes, "prior writer progress exceeds its stopped file"
        previous = written
    return previous


def prior_attempt():
    launch = reference(PRIOR_STATE / "launch.json")
    prior = bound(launch)
    expected = {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
    assert prior["schema"] == "foundation-epoch296-v4-private-assembly-launch-v1"
    assert prior["owner"]["Id"] == PRIOR_UNIT and prior["publication_authorized"] is False
    assert props(PRIOR_UNIT, CLOSURE_FIELDS) == expected
    assert not (Path("/sys/fs/cgroup/system.slice") / PRIOR_UNIT).exists()
    admission = bound(prior["admission"])
    assert admission["preparation"] == reference(PRIOR_STATE / "preparation.json")
    assert admission["holder"] == reference(HOLDER_LAUNCH)
    archive = PRIOR_STATE / "output/epoch-296.jet"
    assert prior["output"] == str(archive)
    cursor = manager_cursor(PRIOR_UNIT, prior["owner"]["InvocationID"], STOPPED)
    identity = stamp(archive)
    assert 0 < identity["length"] < OUTPUT_LIMIT and not identity["mode"] & 0o222
    transcript_path = PRIOR_STATE / "output/assembly-result.json"
    assert stamp(transcript_path)["length"] <= 64 << 10
    transcript = reference(transcript_path)
    last_progress = interrupted_progress(transcript_path.read_text(), identity["length"])
    assert reference(transcript_path) == transcript
    assert not (PRIOR_STATE / "completion.json").exists()
    assert props(PRIOR_UNIT, CLOSURE_FIELDS) == expected and stamp(archive) == identity
    return {
        "schema": "foundation-epoch296-v4-private-assembly-interrupted-drain-v1",
        "launch": launch, "invocation_id": prior["owner"]["InvocationID"], "pid1_stop_cursor": cursor,
        "archive": {"path": str(archive), "identity": identity}, "transcript": transcript,
        "last_reported_bytes": last_progress, "publication_authorized": False,
    }


def holder_remaining(prep, extension_ref):
    assert extension_ref == reference(HOLDER_EXTENSION)
    extension = bound(extension_ref)
    holder_ref = reference(HOLDER_LAUNCH)
    holder = bound(holder_ref)
    selector = bound(prep["selector_drain"])
    complete = bound(selector["completion"])
    manager = props(HOLDER, OWNER + ",ActiveEnterTimestampMonotonic,RuntimeMaxUSec")
    assert {key: manager[key] for key in holder["owner"]} == holder["owner"]
    assert manager["InvocationID"] == complete["holder_invocation"] == selector["holder_invocation"]
    expected = {
        "schema": "foundation-epoch296-prefix-holder-runtime-extension-v1",
        "holder": holder_ref, "mount": holder["mount_witness"], "invocation_id": manager["InvocationID"],
        "process_start_ticks": holder["process_start_ticks"], "prior_runtime_seconds": 28_800,
        "runtime_seconds": 57_600, "publication_authorized": False,
    }
    assert all(extension[key] == value for key, value in expected.items())
    assert manager["RuntimeMaxUSec"] == "16h" and manager["MainPID"] != "0"
    deadline = int(manager["ActiveEnterTimestampMonotonic"]) // 1_000_000 + extension["runtime_seconds"]
    remaining = deadline - time.monotonic_ns() // 1_000_000_000
    assert remaining > RUNTIME + 120, (remaining, RUNTIME + 120)
    return remaining


def route(registry):
    entry = bound(registry)
    assert entry["schema"] == "foundation-epoch296-v4-native-assembly-registration-v2"
    assert entry["unit"] == UNIT and entry["publication_authorized"] is False
    release = bound(entry["release"])
    installation = bound(entry["installation"])
    build = bound(entry["build"])
    assert entry["image"] == build["artifacts"]["verify-virtual-inputs"]
    assert build["publication_authorized"] is False
    assert release["roster"] == entry["roster"] and release["cadence_entry"] == entry["cadence_entry"]
    assert release["qualification"] == entry["qualification"] and release["publication_authorized"] is False
    assert installation["acceptance"] == entry["release"]
    assert installation["standing_binding"] == entry["cadence_entry"]
    assert installation["same_timer_and_hooks"] is True
    assert installation["admission_authorized"] is installation["publication_authorized"] is False
    for key in ("image", "qualification", "roster", "cadence_entry"):
        assert entry[key] == reference(entry[key]["path"])
    manager = props(CADENCE, CADENCE_FIELDS)
    assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    assert entry["cadence_entry"]["path"] + " run ;" in manager["ExecStart"]
    return entry, manager


def take_census(entry):
    folder = BASE / f"horizon262-foundation-roster-296-v4-assembly-retry-{time.time_ns()}"
    census = json.loads(run(entry["roster"]["path"], str(folder), "--active-census", timeout=60))
    assert census == reference(folder / "roster.json")
    return census


def preparation_ref():
    preparation = reference(PRIOR_STATE / "preparation.json")
    prep = bound(preparation)
    assert prep["schema"] == "foundation-epoch296-v4-assembly-preparation-v1" and prep["epoch"] == 296
    assert prep["selector_drain"] == reference(DRAIN)
    assert prep["publication_authorized"] is prep["assembly_admitted"] is False
    return preparation, prep


def fit(roster, preview=False):
    owners, guards, supplemental, extra_disk, extra_ram = live_scope(roster)
    assert HOLDER in roster["owners"] and UNIT not in owners
    prior = owners.get(PRIOR_UNIT)
    draining_ram = 0
    if preview:
        assert prior == bound(roster["active_assembly_296_launch"])["owner"]
        assert prior["Id"] == PRIOR_UNIT and prior["ControlGroup"] == f"/system.slice/{PRIOR_UNIT}"
        assert roster["owners"][PRIOR_UNIT]["systemd"]["MemoryMax"] == prior["MemoryMax"] == str(RAM)
        draining_ram = RAM
        cpu_scope({unit: owner for unit, owner in owners.items() if unit != PRIOR_UNIT},
                  guards, draining_cgroup=prior["ControlGroup"])
    else:
        assert prior is None
        cpu_scope(owners, guards)
    info = os.statvfs(OUTPUT.parent)
    cap = roster["capacity"]
    mem = {key: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
           if (key := line.partition(":")[0]) in ("MemAvailable", "MemTotal")}
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert cap["inherited_non_guard_disk_bytes"] == 0
    assert OUTPUT.parent.stat().st_dev == roster["filesystem_device"]
    floor = cap["required_disk_bytes"] + extra_disk + EVIDENCE
    margins = {
        "home": min(info.f_bavail * info.f_frsize, cap["available_disk_bytes"]) - floor - OUTPUT_LIMIT,
        # Preview the sequential replacement. A new census after drain is
        # still required to authorize its launch.
        "hard_ram": mem["MemTotal"] - cap["required_hard_memory_bytes"] - extra_ram - RAM + draining_ram,
        "live_ram": min(mem["MemAvailable"], cap["available_memory_bytes"])
            - cap["required_remaining_memory_bytes"] - extra_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    assert_same_running(owners, roster)
    return floor, margins, owners, supplemental


def preview_fit(registry):
    entry, manager = route(registry)
    _, prep = preparation_ref()
    census = take_census(entry)
    roster = bound(census)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert (entry, manager) == route(registry)
        _, margins, owners, _ = fit(roster, preview=True)
        extension = reference(HOLDER_EXTENSION)
        remaining = holder_remaining(prep, extension)
        assert_same_running(owners, roster)
        return {
            "schema": "foundation-epoch296-v4-private-assembly-retry-preview-v1",
            "census": census, "prior_owner": owners[PRIOR_UNIT], "margins": margins,
            "holder_extension": extension, "holder_seconds_remaining": remaining,
            "runtime_seconds": RUNTIME, "compression": COMPRESSION,
            "predecessor_hard_ram_released_before_launch": RAM, "admission_issued": False,
            "publication_authorized": False,
        }


def start(registry):
    entry, manager = route(registry)
    preparation, prep = preparation_ref()
    holder_remaining(prep, reference(HOLDER_EXTENSION))
    prior = prior_attempt()
    archive = Path(prior["archive"]["path"])
    fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        assert os.path.samestat(os.fstat(fd), archive.lstat())
        os.fsync(fd)
    finally:
        os.close(fd)
    assert prior == prior_attempt()
    previous = publish(PRIOR_ATTEMPT, prior)
    stamp(RESULT)
    assert not OUTPUT.exists() and RESULT.stat().st_size == 0
    assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    census = take_census(entry)
    roster = bound(census)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert (entry, manager) == route(registry)
        floor, margins, owners, supplemental = fit(roster)
        assert prior_attempt() == bound(previous)
        extension = reference(HOLDER_EXTENSION)
        remaining = holder_remaining(prep, extension)
        assert_same_running(owners, roster)
        receipt = publish(STATE / "admission.json", {
            "schema": "foundation-epoch296-v4-private-assembly-admission-v2", "unit": UNIT,
            "preparation": preparation, "native_registry": registry, "active_roster_release": entry["release"],
            "census": census, "holder": reference(HOLDER_LAUNCH), "holder_extension": extension,
            "holder_seconds_remaining": remaining, "runtime_seconds": RUNTIME,
            "prior_attempt": previous, "compression": COMPRESSION,
            "cpus": sorted(CPUS), "memory_bytes": RAM, "output_bytes": OUTPUT_LIMIT, "evidence_bytes": EVIDENCE,
            "minimum_free_bytes": floor, "margins": margins, "owners": owners, "supplemental": supplemental,
            "image": entry["image"], "recorded_unix_seconds": int(time.time()),
            "assembly_admitted": True, "publication_authorized": False,
        })
        properties = (
            "AllowedCPUs=18-21", "CPUAffinity=18-21", "MemoryMax=16G", "MemorySwapMax=0",
            f"RuntimeMaxSec={RUNTIME}", "PrivateNetwork=yes", "NoNewPrivileges=yes",
            "ProtectHome=read-only", "ProtectSystem=strict", f"ReadWritePaths={OUTPUT.parent}",
            "KillMode=control-group", "Restart=no", "UMask=0077",
            f"StandardOutput=append:{RESULT}", "StandardError=journal",
            "OnSuccess=qa-foundation-296-v4-assembly-collect-v2.service",
        )
        command = [entry["image"]["path"], "assemble-v4", receipt["path"], receipt["sha256"]]
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={prop}" for prop in properties), "--", *command)
        owner = props(UNIT)
        process = Path("/proc") / owner["MainPID"]
        ticks = int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "18-21"
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        assert (process / "exe").samefile(entry["image"]["path"]) and props(UNIT) == owner
        return publish(STATE / "launch.json", {
            "schema": "foundation-epoch296-v4-private-assembly-launch-v2", "admission": receipt,
            "owner": owner, "process_start_ticks": ticks, "image": entry["image"], "output": str(OUTPUT),
            "compression": COMPRESSION, "publication_authorized": False,
        })


def collect():
    launch = reference(STATE / "launch.json")
    started = bound(launch)
    admission = bound(started["admission"])
    invocation = started["owner"]["InvocationID"]
    assert props(UNIT, CLOSURE_FIELDS) == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "", "Job": ""}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    cursor = manager_cursor(UNIT, invocation, SUCCEEDED)
    assert 0 < stamp(RESULT)["length"] < 32 << 10
    result = json.loads(RESULT.read_bytes())
    assert result["schema"] == "foundation-epoch296-v4-private-assembly-completion-v2"
    assert result["admission"] == started["admission"] and result["invocation_id"] == invocation
    assert result["epoch"] == 296 and result["slots"] == 432_000 and result["source_archives"] == 21
    assert result["compression"] == COMPRESSION and result["prior_attempt"] == admission["prior_attempt"]
    assert result["publication_authorized"] is False and result["current_reader_verification_pending"] is True
    archive = result["archive"]
    assert archive["path"] == str(OUTPUT) and archive["identity"] == stamp(OUTPUT)
    prior = bound(result["prior_attempt"])["archive"]
    assert stamp(Path(prior["path"])) == prior["identity"]
    return publish(STATE / "completion.json", {
        "schema": "foundation-epoch296-v4-private-assembly-verified-drain-v2",
        "assembly": result, "launch": launch, "pid1_success_cursor": cursor, "publication_authorized": False,
    })


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["collect"]:
        print(json.dumps(collect()))
    else:
        assert len(sys.argv) == 4 and sys.argv[1] in ("launch", "preview")
        action = {"launch": start, "preview": preview_fit}[sys.argv[1]]
        print(json.dumps(action({"path": sys.argv[2], "sha256": sys.argv[3]})))
