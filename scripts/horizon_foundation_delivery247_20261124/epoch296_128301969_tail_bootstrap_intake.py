"""Stage the pinned epoch 296 final-tail bootstrap within the standing cadence."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
ARGS = sys.argv[1:]
RETRY = "--retry" in ARGS
VERSION = "v2" if RETRY else "v1"
PREVIOUS = BASE / "horizon296-128301969-tail-bootstrap-intake-v1"
STATE = BASE / f"horizon296-128301969-tail-bootstrap-intake-{VERSION}"
RETIREMENT = BASE / "horizon263-obsolete-cid-index-retirement-v1/completion.json"
SOURCE = BASE / "horizon296-final-tail-128311552-source-v1/source.json"
PREDECESSOR = BASE / "horizon296-128301969-direct-split-v1"
RELEASE = BASE / "horizon296-128301969-direct-split-fleet-v1/acceptance.json"
ROUTE = BASE / "horizon296-128287189-successor-bootstrap-intake-v1/admission.json"
OUTPUT = Path(f"/home/ubuntu/.jetstreamer-private/epoch296-128301969-single-copy-bootstrap-intake-{VERSION}")
UNIT = f"foundation-296-128301969-tail-bootstrap-intake-{VERSION}.service"
RECEIVER = BASE / "horizon296-128258593-single-copy-intake-preparation-v1/restore_single_copy.py"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
GCLOUD = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud"
SLOT = 128301969
TRANSFER_RAM = 4 << 30
EVIDENCE = 128 << 20
RUNTIME = 1250
CONCURRENT_GROWTH_RESERVE = (4 << 30) if RETRY else 0
WATCHERS = {
    "epoch231-99926737-retained-terminal-v1.service": (
        BASE / "horizon231-99926737-retained-runtime-v1/terminal-watcher.json", "9", 2 << 30),
    "epoch266-window-115107409-retained-terminal-v2.service": (
        BASE / "horizon266-window-115063170-115107409-retained-runtime-v2/terminal-watcher-live.json", "15", 1 << 30),
}
assert os.geteuid() == 0 and __debug__
os.umask(0o077)
ops = runpy.run_path(str(HELPER))
ref, bound, props, run, seal, cpus, closed = (
    ops[key] for key in ("ref", "bound", "props", "run", "seal", "cpus", "closed")
)
assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"


class WaitForWindow(Exception):
    pass


def inputs():
    if RETRY:
        prior = bound(ref(PREVIOUS / "failure.json"))
        assert prior["transfer_drained"] and prior["no_partial_remains"] and not prior["custody_established"]
        assert prior["shortfall_bytes"] == 1_802_237 and not (PREVIOUS / "custody.json").exists()
    source = ref(SOURCE)
    assert source["sha256"] == "f5d01469d63d9c5645e236ec780cbfe723521d537b41567db32e007f81654c22"
    plan = bound(source)
    assert plan["epoch"] == 296 and plan["canonical_boundary_verified_by_rpc"]
    assert plan["target_epoch_output"] == [128301970, 128303999]
    assert plan["qualified_replay_span"] == [128301970, 128311552]
    assert plan["requires_separately_qualified_epoch296_output_selection"]
    bootstrap, terminal = plan["snapshot_metadata"]
    assert bootstrap["slot"] == SLOT and terminal["slot"] == 128311552
    identity = bootstrap["object"]
    assert identity["generation"] == "1649156952202007" and identity["size"] == 21_618_545_922
    wire = ref(STATE / "wire.json")
    proof = bound(wire)
    assert proof["source"] == source and proof["uri"] == identity["storage_url"]
    assert proof["received_bytes"] == 4096 and proof["verified_zstd_header"]
    readback = bound(proof["gcs_metadata"])
    assert all(readback[key] == expected for key, expected in identity.items())
    registration = ref(PREDECESSOR / "cadence-registration.json")
    launch = bound(registration)
    profile = bound(launch["profile"])
    progress = bound(ref(PREDECESSOR / "first-protected-progress.json"))
    assert launch["invocation_id"] == progress["invocation_id"] == "9103440d92924ae588c6f8ec3df334a0"
    assert progress["registration"] == registration and progress["guard_success_cursor"]
    assert progress["progress"][0]["slot"] < progress["progress"][1]["slot"]
    assert profile["last_slot"] == SLOT and profile["expected_terminal_accounts_hash"] in identity["name"]
    assert not launch["canonical_epoch_publication_authorized"]
    terminal_path = PREDECESSOR / "terminal.json"
    if terminal_path.is_file():
        completed = bound(ref(terminal_path))
        assert completed["launch"] == registration and completed["state"] == "checkpoint-verified"
    receiver = ref(RECEIVER)
    assert receiver["sha256"] == "e27f8b7b6a0a7989a294837c90c7ab1c1c63ea25b57699289ef128486d00a69e"
    assert not RECEIVER.stat().st_mode & 0o222
    route = bound(ref(ROUTE))
    return source, identity, wire, registration, receiver, route


def idle_seconds():
    timer = run("busctl", "get-property", "org.freedesktop.systemd1",
                "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
                "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    return int(timer.split()[1]) / 1e6 - time.monotonic()


def require_window():
    assert props(ops["TIMER"], "ActiveState,InvocationID") == {
        "ActiveState": "active", "InvocationID": ops["TIMER_IID"]}
    for unit in (ops["CADENCE"], "gent-foundation-dashboard.service"):
        if props(unit, "ActiveState,Job") != {"ActiveState": "inactive", "Job": ""}:
            raise WaitForWindow
    if idle_seconds() <= RUNTIME + 120:
        raise WaitForWindow


def census_and_admit():
    source, identity, wire, registration, receiver, route = inputs()
    require_window()
    retry_fit = {}
    if RETRY:
        if not RETIREMENT.is_file():
            raise WaitForWindow
        release_263 = ref(RETIREMENT)
        retired = bound(release_263)
        assert retired["target_absent"] and retired["retired_allocated_bytes"] == 11_036_614_656
        assert retired["canonical_archive_retained"]
        retry_fit = {"retirement": release_263,
                     "additional_concurrent_growth_reserve_bytes": CONCURRENT_GROWTH_RESERVE}
    release = bound(ref(RELEASE))
    qualification = bound(release["qualification"])
    assert qualification["same_cutoff_equivalent"] and not qualification["admission_issued"]
    assert release["roster"] == qualification["roster"] == ref(release["roster"]["path"])
    command = props(ops["CADENCE"], "ExecStart")["ExecStart"]
    assert ref(release["binding"]["path"]) == release["binding"]
    assert release["binding"]["path"] + " run" in command
    directory = BASE / f"horizon262-foundation-roster-296-tail-intake-{time.time_ns()}"
    quote = subprocess.run([release["roster"]["path"], str(directory), "--active-census"],
                           capture_output=True, text=True, timeout=75)
    if quote.returncode != 0 and "cadence lock is busy" in quote.stderr:
        raise WaitForWindow
    quote.check_returncode()
    census = json.loads(quote.stdout)
    assert census == ref(directory / "roster.json")
    roster = bound(census)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise WaitForWindow from None
        require_window()
        assert props(ops["CADENCE"], "ExecStart")["ExecStart"] == command
        assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
        cap = roster["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        assert not roster["admission_issued"]
        owners = {name: props(name) for name in roster["owners"]}
        assert all(actor == {key: roster["owners"][name]["systemd"][key] for key in actor}
                   for name, actor in owners.items())
        guards = {}
        for row in roster["periodic_guards"].values():
            assert props(row["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState": "active", "InvocationID": row["timer_invocation_id"], "Unit": row["unit"]}
            guards[row["unit"]] = props(row["unit"], "AllowedCPUs")
        live = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--no-legend", "--plain", "--no-pager").splitlines()
            if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                "jetstreamer-", "gent-foundation"))}
        support = ops["supplemental"](live - WATCHERS.keys(), owners, guards)
        for unit in live.intersection(WATCHERS) - owners.keys():
            path, cpu, ram = WATCHERS[unit]
            link = ref(path)
            evidence = bound(link)
            actor = props(unit)
            assert evidence["unit"] == unit and not evidence["publication_authorized"]
            assert evidence["registration"] == ref(path.parent / "cadence-registration.json")
            assert (actor["InvocationID"], actor["MainPID"]) == (
                evidence["watcher"]["InvocationID"], evidence["watcher"]["MainPID"])
            assert actor["ActiveState"] == "active" and actor["ControlGroup"] == f"/system.slice/{unit}"
            assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == (cpu, str(ram), "0")
            support[unit] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": link}
        physical = {36, 37, 100, 101}
        assert all(cpus(actor["AllowedCPUs"]).isdisjoint(physical)
                   for actor in (*owners.values(), *guards.values(),
                                 *(item["owner"] for item in support.values())))
        for cpu in (36, 37):
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
        assert physical <= cpus(Path("/sys/devices/system/cpu/online").read_text())
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or mask.isdisjoint(physical) or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        fs = os.statvfs(OUTPUT.parent)
        assert STATE.stat().st_dev == OUTPUT.parent.stat().st_dev == roster["filesystem_device"]
        floor = cap["required_disk_bytes"] + sum(item["disk_bytes"] for item in support.values()) + EVIDENCE
        ram = TRANSFER_RAM + sum(int(item["owner"]["MemoryMax"]) for item in support.values())
        size = identity["size"]
        margins = {
            "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize)
            - floor - size - CONCURRENT_GROWTH_RESERVE,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - ram,
            "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - ram,
        }
        fit = seal(directory / "single-copy-fit.json", {
            "census": census, "support": support, "margins": margins, "source": source,
            "bootstrap_home_bytes": size + EVIDENCE, "transfer_ram_bytes": TRANSFER_RAM,
            "minimum_free_bytes": floor, "admission_issued": False, "publication_authorized": False,
            **retry_fit,
        })
        print(json.dumps({"fit": fit, "margins": margins}), flush=True)
        if min(margins.values()) < 0:
            raise WaitForWindow
        require_window()
        assert props(UNIT, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        OUTPUT.mkdir(mode=0o700)
        os.chown(OUTPUT, 1000, 1000)
        destination = OUTPUT / Path(identity["name"]).name
        receipt = OUTPUT / "gcs-restore.json"
        admission = seal(STATE / "admission.json", {
            "schema": f"foundation-epoch296-128301969-tail-bootstrap-intake-admission-{VERSION}",
            "source": source, "identity": identity, "receiver": receiver, "wire": wire,
            "predecessor": registration, "fit": fit, "destination": str(destination),
            "receipt": str(receipt), "maximum_elapsed_seconds": RUNTIME,
            "replay_admitted": False, "publication_authorized": False,
        })
        settings = ("AllowedCPUs=36-37", "CPUAffinity=36-37", "MemoryMax=4G", "MemorySwapMax=0",
            "TasksMax=128", f"RuntimeMaxSec={RUNTIME}", f"LimitFSIZE={size}",
            "User=ubuntu", "Group=ubuntu", "ProtectSystem=strict", "ProtectHome=read-only",
            f"ReadWritePaths={OUTPUT} /home/ubuntu/.config/gcloud", "NoNewPrivileges=yes",
            "UMask=0077", "OOMPolicy=kill", "Restart=no",
            f"StandardOutput=append:{STATE}/intake.log", f"StandardError=append:{STATE}/intake.log")
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
            *("--property=" + setting for setting in settings),
            "--setenv=CLOUDSDK_CORE_DISABLE_PROMPTS=1", "--setenv=CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
            "--setenv=CLOUDSDK_CONFIG=/home/ubuntu/.config/gcloud",
            "--setenv=CLOUDSDK_STORAGE_PROCESS_COUNT=1", "--setenv=CLOUDSDK_STORAGE_THREAD_COUNT=4",
            "--", "/usr/bin/python3", "-IB", str(RECEIVER), "--gcloud-bin", GCLOUD,
            "--gcloud-account", route["account"], "--billing-project", route["billing_project"],
            "--versioned-uri", identity["storage_url"], "--destination", str(destination),
            "--expected-size", str(size), "--expected-crc32c", identity["crc32c_hash"],
            "--expected-md5", identity["md5_hash"], "--receipt", str(receipt), "--filesystem", "/",
            "--minimum-free-bytes", str(floor), timeout=20)
        actor = props(UNIT)
        assert actor["Id"] == UNIT and actor["ActiveState"] == "active"
        assert actor["AllowedCPUs"] == "36-37" and actor["MemoryMax"] == str(TRANSFER_RAM)
        launch = seal(STATE / "launch.json", {"admission": admission, "owner": actor})
        print(json.dumps({"launch": launch, "invocation": actor["InvocationID"]}), flush=True)
        return launch


def close_intake(launch):
    started = bound(launch)
    booking = bound(started["admission"])
    identity = booking["identity"]
    invocation = started["owner"]["InvocationID"]
    for _ in range(RUNTIME // 5 + 12):
        owner = props(UNIT, "ActiveState,InvocationID,Result,MainPID,ControlGroup")
        assert owner["ActiveState"] != "failed", owner
        if owner["ActiveState"] == "inactive":
            break
        assert owner["InvocationID"] == invocation
        time.sleep(5)
    _, cursor = closed(UNIT, invocation)
    snapshot, receipt = (Path(booking[key]) for key in ("destination", "receipt"))
    assert snapshot.parent == receipt.parent == OUTPUT
    for path in (snapshot, receipt):
        assert path.resolve(strict=True) == path
        stamp = path.lstat()
        assert stat.S_ISREG(stamp.st_mode) and stamp.st_uid == 1000 and stamp.st_nlink == 1
        assert stat.S_IMODE(stamp.st_mode) == 0o600
    assert receipt.stat().st_size < 65536
    restored = json.loads(receipt.read_bytes())
    file, remote = restored["file"], restored["remote_object"]
    assert restored["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
    assert restored["source"] == "generation-pinned-download"
    assert restored["script_sha256"] == booking["receiver"]["sha256"]
    assert restored["snapshot_slot"] == SLOT and restored["generation"] == int(identity["generation"])
    assert restored["destination"] == str(snapshot) and restored["versioned_uri"] == identity["storage_url"]
    assert restored["remote_mutations"] is restored["r2_mutations"] is False
    assert (remote["bucket"], remote["name"], remote["generation"], remote["versioned_uri"]) == (
        identity["bucket"], identity["name"], int(identity["generation"]), identity["storage_url"])
    assert file["size"] == remote["size"] == identity["size"]
    assert file["crc32c_base64"] == remote["crc32c_base64"] == identity["crc32c_hash"]
    assert file["md5_base64"] == remote["md5_base64"] == identity["md5_hash"]
    assert len(file["sha256"]) == 64 and all(char in "0123456789abcdef" for char in file["sha256"])
    for path in (snapshot, receipt):
        stamp = path.lstat()
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as handle:
            current = os.fstat(handle.fileno())
            assert (current.st_ino, current.st_dev, current.st_nlink) == (stamp.st_ino, stamp.st_dev, 1)
            if path == snapshot:
                assert (stamp.st_ino, stamp.st_dev, stamp.st_size, stamp.st_mtime_ns) == (
                    file["inode"], file["device"], file["size"], file["mtime_ns"])
            os.fchown(handle.fileno(), 0, 1000)
            os.fchmod(handle.fileno(), 0o440)
            os.fsync(handle.fileno())
    os.chown(OUTPUT, 0, 1000)
    OUTPUT.chmod(0o750)
    fd = os.open(OUTPUT, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    stamp = snapshot.lstat()
    assert (stamp.st_ino, stamp.st_dev, stamp.st_size, stamp.st_mtime_ns) == (
        file["inode"], file["device"], file["size"], file["mtime_ns"])
    print(json.dumps(seal(STATE / "custody.json", {
        "schema": f"foundation-epoch296-128301969-tail-bootstrap-custody-{VERSION}",
        "launch": launch, "admission": started["admission"], "source": booking["source"],
        "receiver_receipt": ref(receipt), "invocation_id": invocation, "pid1_success_cursor": cursor,
        "copy_drained": True, "whole_file_sha256_verified_by_restore": True, "bootstrap_slot": SLOT,
        "input": {"path": str(snapshot), "generation": identity["generation"], "bytes": stamp.st_size,
                  "sha256": file["sha256"], "crc32c": identity["crc32c_hash"], "md5": identity["md5_hash"],
                  "device": stamp.st_dev, "inode": stamp.st_ino, "mtime_ns": stamp.st_mtime_ns,
                  "ctime_ns": stamp.st_ctime_ns},
        "replay_admitted": False, "publication_authorized": False,
    })), flush=True)


if ARGS in (["static"], ["static", "--retry"]):
    source, identity, wire, registration, receiver, _ = inputs()
    print(json.dumps({"source": source, "wire": wire, "producer": registration, "receiver": receiver,
                      "bootstrap_size": identity["size"]}))
elif ARGS in (["await"], ["await", "--retry"]):
    inputs()
    if (STATE / "custody.json").is_file():
        print(json.dumps(ref(STATE / "custody.json")))
    else:
        if (STATE / "launch.json").is_file():
            launch = ref(STATE / "launch.json")
        else:
            assert not (STATE / "admission.json").exists() and not OUTPUT.exists()
            deadline = time.monotonic() + 7 * 3600
            while time.monotonic() < deadline:
                try:
                    launch = census_and_admit()
                    break
                except WaitForWindow:
                    assert not (STATE / "admission.json").exists()
                    time.sleep(45)
            else:
                raise SystemExit("No admitted final-tail input window before the operator deadline")
        close_intake(launch)
else:
    raise SystemExit("expected static or await, optionally followed by --retry")
