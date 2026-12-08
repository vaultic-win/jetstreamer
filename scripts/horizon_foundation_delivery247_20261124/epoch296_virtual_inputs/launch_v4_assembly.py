"""Take a fresh Foundation fit and run the private, single-copy epoch 296 assembly."""

import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

from prepare_v4_on_drain import BASE, BUILD, BUILD_SHA, DRAIN, STATE, bound, publish, reference

CONTROL = BASE / "horizon-seven-publication-controller-v222"
CADENCE = "foundation-publication-cadence-v222.service"
RETAINED_212 = (
    (BASE / "horizon212-91635541-retained-fleet-v1", "v1", "retained"),
    (BASE / "horizon212-91635541-retained-fleet-v2", "v2", "four-cpu"),
    (BASE / "horizon212-91635541-retained-fleet-v3", "v3", "live-floor"),
)
HOLDER = "foundation-296-retained-prefix-restore-v2.service"
HOLDER_LAUNCH = BASE / "horizon296-retained-prefix-restore-v2/launch.json"
UNIT = "foundation-296-v4-private-assembly-v1.service"
OUTPUT = STATE / "output/epoch-296.jet"
RESULT = STATE / "output/assembly-result.json"
CPUS = {18, 19, 20, 21}
SIBLINGS = CPUS | {82, 83, 84, 85}
RAM = 16 << 30
OUTPUT_LIMIT = 256 << 30
EVIDENCE = 256 << 20
RUNTIME = 7_200
OWNER = "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax"
SUPPORT = {
    "epoch266-window-115114663-retained-terminal-v1.service": (
        BASE / "horizon266-window-115063170-115114663-retained-runtime-v1/terminal-watcher-live.json",
        "owner", 64 << 20,
    ),
    "epoch230-retained-99633916-disk-terminal-v1.service": (
        BASE / "horizon230-99633916-disk-production-v1/terminal-watcher.json",
        "watcher", 128 << 20,
    ),
    "qa-227-checkpoint-98241655-retained-controller-v1.service": (
        BASE / "horizon227-checkpoint-98241655-retained-production-v1/controller-retry-v2/controller-launch.json",
        "owner", 16 << 20,
    ),
    "qa-229-hourly-98977566-disk-trace-controller-v1.service": (
        BASE / "horizon229-98977566-trace-fleet-v1/controller-launch.json",
        "owner", 128 << 20,
    ),
}
PREFIXES = ("qa-", "epoch", "horizon-", "foundation-", "archive-", "jetstreamer-", "checkpoint-foundation-", "gent-foundation")


def run(*argv, timeout=30):
    return subprocess.check_output(argv, text=True, timeout=timeout).strip()


def props(unit, names=OWNER):
    return dict(line.split("=", 1) for line in run("systemctl", "show", unit, "-p", names).splitlines())


def running():
    output = run("systemctl", "list-units", "--type=service", "--state=running,activating", "--plain", "--no-legend")
    return {line.split()[0]: props(line.split()[0]) for line in output.splitlines() if line.startswith(PREFIXES)}


def cpus(value):
    result = set()
    for span in value.replace(",", " ").split():
        first, _, last = span.partition("-")
        result.update(range(int(first), int(last or first) + 1))
    return result


def current_release(registry):
    entry = bound(registry)
    assert entry["schema"] == "foundation-epoch296-v4-native-assembly-registration-v1"
    assert entry["unit"] == UNIT and entry["publication_authorized"] is False
    assert entry["image"] == bound({"path": str(BUILD / "output/build.json"), "sha256": BUILD_SHA})["artifacts"]["verify-virtual-inputs"]
    for label in ("image", "native_scope_proof"):
        assert reference(entry[label]["path"]) == entry[label]
    release = bound(entry["release"])
    installation = bound(entry["installation"])
    assert installation["schema"] == "foundation-epoch296-v4-native-roster-installation-v1"
    assert installation["acceptance_sha256"] == entry["release"]["sha256"]
    assert installation["entry_sha256"] == release["cadence_entry"]["sha256"]
    assert installation["same_timer_and_hooks"] is True
    assert installation["admission_authorized"] is installation["publication_authorized"] is False
    assert release["qualification"] == entry["native_scope_proof"]
    assert release["publication_authorized"] is False
    for label in ("roster", "cycle", "cadence_entry"):
        assert reference(release[label]["path"]) == release[label]
    service = props(CADENCE, "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess")
    assert (service["ActiveState"], service["Job"], service["Result"]) == ("inactive", "", "success")
    active_ref = entry["release"]
    active_installation = entry["installation"]
    for directory, version, qualification in RETAINED_212:
        if release["cadence_entry"]["path"] + " run ;" in service["ExecStart"]:
            break
        successor_ref = reference(directory / "acceptance.json")
        successor = bound(successor_ref)
        install_ref = reference(directory / "installation.json")
        installation = bound(install_ref)
        assert successor["schema"] == f"foundation-epoch212-91635541-retained-fleet-release-{version}"
        assert installation["schema"] == f"foundation-epoch212-91635541-retained-fleet-installation-{version}"
        assert successor["previous_release"] == active_ref
        assert successor["previous_binding"] == release["cadence_entry"]
        assert successor["previous_roster"] == release["roster"]
        assert installation["acceptance"] == successor_ref and installation["prior_installation"] == active_installation
        assert installation["same_timer_and_hooks"] is True
        assert installation["admission_authorized"] is installation["publication_authorized"] is False
        assert successor["admission_authorized"] is successor["publication_authorized"] is False
        assert installation["standing_binding"] == successor["cadence_entry"]
        assert installation["same_cutoff_qualification"] == successor["qualification"]
        proof = bound(successor["qualification"])
        assert proof["schema"] == f"foundation-epoch212-91635541-{qualification}-same-cutoff-v1"
        assert proof["same_cutoff_equivalent"] is True and proof["previous_release"] == active_ref
        assert proof["roster"] == successor["roster"]
        for label in ("roster", "cycle", "cadence_entry"):
            assert reference(successor[label]["path"]) == successor[label]
        active_ref, active_installation, release = successor_ref, install_ref, successor
    assert release["cadence_entry"]["path"] + " run ;" in service["ExecStart"]
    return entry, release, service, active_ref


def holder_remaining(prep):
    selector = bound(prep["selector_drain"])
    complete = bound(selector["completion"])
    holder = bound(reference(HOLDER_LAUNCH))
    manager = props(HOLDER, OWNER + ",ActiveEnterTimestampMonotonic,RuntimeMaxUSec")
    assert {key: manager[key] for key in holder["owner"]} == holder["owner"]
    assert manager["InvocationID"] == complete["holder_invocation"] == selector["holder_invocation"]
    assert manager["RuntimeMaxUSec"] == "8h" and manager["MainPID"] != "0"
    deadline = int(manager["ActiveEnterTimestampMonotonic"]) // 1_000_000 + 8 * 3600
    remaining = deadline - time.monotonic_ns() // 1_000_000_000
    assert remaining > RUNTIME + 120, "retained holder must outlive the bounded assembly"
    return remaining


def cpu_scope(owners, guard_units, draining_cgroup=None):
    for row in owners.values():
        assert row["AllowedCPUs"] and not (cpus(row["AllowedCPUs"]) & SIBLINGS), row["Id"]
    for guard in guard_units:
        assert not (cpus(props(guard, "AllowedCPUs")["AllowedCPUs"]) & SIBLINGS), guard
    for cpu in CPUS:
        mask = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
        assert cpus(mask) == {cpu, cpu + 64}
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(task.name))
            if len(mask) != os.cpu_count() and mask & SIBLINGS:
                if draining_cgroup and (task / "cgroup").read_text().strip() == f"0::{draining_cgroup}":
                    continue
                assert not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue


def checked_guard_timers(roster):
    guards = set()
    for row in roster["periodic_guards"].values():
        assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"],
        }
        guards.add(row["unit"])
    return guards


def assert_same_running(owners, roster):
    guards = checked_guard_timers(roster)
    # The timer is the durable guard owner. Its periodic service can enter or
    # leave the running list between two otherwise identical samples.
    before = {unit: owner for unit, owner in owners.items() if unit not in guards}
    current = {unit: owner for unit, owner in running().items() if unit not in guards}
    assert before == current, sorted(before.keys() ^ current.keys())


def live_scope(roster, support_bindings=None, *, owners=None):
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    assert roster["schema"] == "foundation-active-capacity-census-v1"
    assert roster["publication_authorized"] is roster["admission_issued"] is False
    owners = running() if owners is None else owners
    native = roster["owners"]
    for unit, row in native.items():
        assert owners[unit] == {key: row["systemd"][key] for key in owners[unit]}, unit
    guards = checked_guard_timers(roster)
    supplemental = {}
    supplemental_disk = 0
    supplemental_ram = 0
    known_support = SUPPORT | (support_bindings or {})
    for unit in owners.keys() - native.keys() - guards:
        assert unit in known_support, f"live support lacks an exact assembly fit binding: {unit}"
        path, key, disk = known_support[unit]
        receipt = reference(path)
        proof = bound(receipt)
        assert proof["publication_authorized"] is False
        assert owners[unit] == {field: proof[key][field] for field in OWNER.split(",")}
        assert owners[unit]["MemorySwapMax"] == "0"
        supplemental[unit] = receipt
        supplemental_disk += disk
        supplemental_ram += int(owners[unit]["MemoryMax"])
    return owners, guards, supplemental, supplemental_disk, supplemental_ram


def fit(roster, service, exact_release, prep):
    assert props(CADENCE, "ActiveState,InvocationID,Job,Result,ExecStart,OnSuccess") == service
    owners, guards, supplemental, supplemental_disk, supplemental_ram = live_scope(roster)
    assert HOLDER in roster["owners"] and UNIT not in owners
    cpu_scope(owners, guards)
    info = os.statvfs(OUTPUT.parent)
    cap = roster["capacity"]
    mem = {key: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
           if (key := line.partition(":")[0]) in ("MemAvailable", "MemTotal")}
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert cap["inherited_non_guard_disk_bytes"] == 0
    assert OUTPUT.parent.stat().st_dev == roster["filesystem_device"]
    floor = cap["required_disk_bytes"] + supplemental_disk + EVIDENCE
    margins = {
        "home": min(info.f_bavail * info.f_frsize, cap["available_disk_bytes"]) - floor - OUTPUT_LIMIT,
        "hard_ram": mem["MemTotal"] - cap["required_hard_memory_bytes"] - supplemental_ram - RAM,
        "live_ram": min(mem["MemAvailable"], cap["available_memory_bytes"])
            - cap["required_remaining_memory_bytes"] - supplemental_ram - RAM,
    }
    assert min(margins.values()) >= 0, margins
    assert_same_running(owners, roster)
    assert reference(exact_release["path"]) == exact_release
    return floor, margins, owners, supplemental, holder_remaining(prep)


def launch(registry):
    entry, release, service, active_ref = current_release(registry)
    preparation = reference(STATE / "preparation.json")
    prep = bound(preparation)
    assert prep["schema"] == "foundation-epoch296-v4-assembly-preparation-v1" and prep["epoch"] == 296
    assert prep["selector_drain"] == reference(DRAIN)
    assert prep["publication_authorized"] is prep["assembly_admitted"] is False
    assert not OUTPUT.exists() and not RESULT.exists()
    assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    folder = BASE / f"horizon262-foundation-roster-296-v4-assembly-{time.time_ns()}"
    census = json.loads(run(release["roster"]["path"], str(folder), "--active-census", timeout=60))
    assert census == reference(folder / "roster.json")
    roster = bound(census)
    with (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        minimum, margins, owners, support, remaining = fit(roster, service, active_ref, prep)
        receipt = publish(STATE / "admission.json", {
            "schema": "foundation-epoch296-v4-private-assembly-admission-v1", "unit": UNIT,
            "preparation": preparation, "native_registry": registry, "active_roster_release": active_ref,
            "census": census,
            "holder": reference(HOLDER_LAUNCH), "holder_seconds_remaining": remaining,
            "cpus": sorted(CPUS), "memory_bytes": RAM, "output_bytes": OUTPUT_LIMIT, "evidence_bytes": EVIDENCE,
            "minimum_free_bytes": minimum, "margins": margins, "owners": owners, "supplemental": support,
            "image": entry["image"], "recorded_unix_seconds": int(time.time()),
            "assembly_admitted": True, "publication_authorized": False,
        })
        properties = [
            "AllowedCPUs=18-21", "CPUAffinity=18-21", "MemoryMax=16G", "MemorySwapMax=0",
            f"RuntimeMaxSec={RUNTIME}", "PrivateNetwork=yes", "NoNewPrivileges=yes",
            "ProtectHome=read-only", "ProtectSystem=strict", f"ReadWritePaths={OUTPUT.parent}",
            "KillMode=control-group", "Restart=no", "UMask=0077",
            f"StandardOutput=append:{RESULT}",
        ]
        command = [entry["image"]["path"], "assemble-v4", receipt["path"], receipt["sha256"]]
        run("systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
            *(f"--property={property}" for property in properties), "--", *command)
        owner = props(UNIT)
        process = Path("/proc") / owner["MainPID"]
        ticks = int((process / "stat").read_text().rsplit(")", 1)[1].split()[19])
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == "18-21"
        assert owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        assert (process / "exe").samefile(entry["image"]["path"]) and props(UNIT) == owner
        return publish(STATE / "launch.json", {
            "schema": "foundation-epoch296-v4-private-assembly-launch-v1", "admission": receipt,
            "owner": owner, "process_start_ticks": ticks, "image": entry["image"],
            "output": str(OUTPUT), "publication_authorized": False,
        })


def collect():
    reference_ = reference(STATE / "launch.json")
    started = bound(reference_)
    invocation = started["owner"]["InvocationID"]
    manager = props(UNIT, "ActiveState,MainPID,ControlGroup,ExecMainStatus,Result")
    assert manager == {"ActiveState": "inactive", "MainPID": "0", "ControlGroup": "",
                       "ExecMainStatus": "0", "Result": "success"}
    assert not (Path("/sys/fs/cgroup/system.slice") / UNIT).exists()
    journal = json.loads(run("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1",
                             "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={invocation}",
                             "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"))
    assert journal["INVOCATION_ID"] == invocation and journal["UNIT"] == UNIT
    metadata = RESULT.lstat()
    assert metadata.st_uid == 0 and stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1
    assert 0 < metadata.st_size < 32 << 10
    result = json.loads(RESULT.read_bytes())
    assert result["schema"] == "foundation-epoch296-v4-private-assembly-completion-v1"
    assert result["admission"] == started["admission"] and result["invocation_id"] == invocation
    assert result["epoch"] == 296 and result["slots"] == 432_000 and result["source_archives"] == 21
    assert result["publication_authorized"] is False and result["current_reader_verification_pending"] is True
    identity = result["archive"]["identity"]
    archive = OUTPUT.lstat()
    assert result["archive"]["path"] == str(OUTPUT) and stat.S_ISREG(archive.st_mode)
    assert (archive.st_dev, archive.st_ino, archive.st_size, archive.st_mtime_ns, archive.st_ctime_ns) == (
        identity["device"], identity["inode"], identity["length"], identity["mtime_ns"], identity["ctime_ns"],
    )
    return publish(STATE / "completion.json", {
        "schema": "foundation-epoch296-v4-private-assembly-verified-drain-v1",
        "assembly": result, "launch": reference_, "pid1_success_cursor": journal["__CURSOR"],
        "publication_authorized": False,
    })


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["collect"]:
        print(json.dumps(collect()))
        return
    assert len(sys.argv) == 4 and sys.argv[1] == "launch"
    print(json.dumps(launch({"path": sys.argv[2], "sha256": sys.argv[3]})))


if __name__ == "__main__":
    main()
