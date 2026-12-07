"""Receive epoch 227's generation-pinned successor without a second local copy."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
SOURCE = BASE / "horizon227-98217355-source-v1/source.json"
STATE = BASE / "horizon227-98209556-successor-bootstrap-intake-v1"
OUTPUT = Path("/home/ubuntu/.jetstreamer-private/epoch227-98209556-single-copy-bootstrap-intake-v1")
UNIT = "foundation-227-98209556-successor-bootstrap-intake-v1.service"
PRIOR_INTAKE = BASE / "horizon296-128301969-tail-bootstrap-intake-v2"
PRIOR_INTAKE_UNIT = "foundation-296-128301969-tail-bootstrap-intake-v2.service"
RELEASE = BASE / "horizon296-128301969-direct-split-fleet-v1/acceptance.json"
ACCESS = BASE / "horizon296-128287189-successor-bootstrap-intake-v1/admission.json"
RECEIVER = BASE / "horizon296-128258593-single-copy-intake-preparation-v1/restore_single_copy.py"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
GCLOUD = "/home/linuxbrew/.linuxbrew/share/google-cloud-sdk/bin/gcloud"
RUNTIME = 900
RAM = 4 << 30
EVIDENCE = 128 << 20
CONCURRENT_GROWTH_RESERVE = 2 << 30
WATCHERS = {
    "epoch231-99926737-retained-terminal-v1.service":
        BASE / "horizon231-99926737-retained-runtime-v1/terminal-watcher.json",
    "epoch266-window-115107409-retained-terminal-v2.service":
        BASE / "horizon266-window-115063170-115107409-retained-runtime-v2/terminal-watcher-live.json",
}
assert os.geteuid() == 0 and __debug__
os.umask(0o077)
ops = runpy.run_path(str(HELPER))
ref, bound, props, run, seal, cpus, closed = (
    ops[name] for name in ("ref", "bound", "props", "run", "seal", "cpus", "closed")
)
assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"


class WaitForWindow(Exception):
    """A protected owner or insufficient remaining capacity delays the next attempt."""


def exact_inputs():
    source_ref = ref(SOURCE)
    assert source_ref["sha256"] == "321da566f6064841e3f4fda30dda2a11ee4b14c6cc8a92b740d980aa57b7ad74"
    source = bound(source_ref)
    assert source["schema"] == "foundation-epoch227-98217355-finalized-source-v1"
    assert (source["epoch"], source["first_slot"], source["last_slot"]) == (227, 98209557, 98217355)
    assert source["positions"] == 7799 and source["blocks"] == 7100
    assert source["finalized_count_matches_block_height_delta"] and not source["publication_authorized"]
    overlap = source["predecessor_strict_overlap"]
    completed = bound(overlap)
    assert completed["strict_overlap_accepted"] and completed["compared_positions"] == 45869
    assert completed["pid1_success_cursor"] and not completed["publication_authorized"]
    sealed = bound(source["bootstrap_metadata"])
    assert (sealed["generation"], sealed["size"]) == ("1632781184986691", 10203474171)
    assert sealed["bucket"] == "mainnet-beta-ledger-us-ny5"
    assert Path(sealed["name"]).name.startswith("snapshot-98209556-")
    assert sealed["storage_url"] == f"gs://{sealed['bucket']}/{sealed['name']}#{sealed['generation']}"
    durable = bound(source["terminal_metadata"])
    assert durable["generation"] == "1632781183020481"
    assert Path(durable["name"]).name.startswith("snapshot-98217355-")
    wire_ref = ref(STATE / "wire.json")
    assert wire_ref["sha256"] == "c87a0bed222b0f0383e85c752b80444bd98015bdf5b320afc537ba5b71f3b52b"
    wire = bound(wire_ref)
    assert wire["metadata_sha256"] == source["bootstrap_metadata"]["sha256"]
    assert wire["generation"] == sealed["generation"] and wire["size"] == sealed["size"]
    header = (STATE / "bootstrap-head.zst").read_bytes()
    assert len(header) == wire["range_bytes"] == 4096 and header.startswith(b"\x28\xb5\x2f\xfd")
    assert hashlib.sha256(header).hexdigest() == wire["wire_sha256"]
    receiver = ref(RECEIVER)
    assert receiver["sha256"] == "e27f8b7b6a0a7989a294837c90c7ab1c1c63ea25b57699289ef128486d00a69e"
    assert RECEIVER.stat().st_mode & 0o222 == 0
    return source_ref, sealed, wire_ref, overlap, receiver


def require_window():
    timer = run("busctl", "get-property", "org.freedesktop.systemd1",
        "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
        "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    assert props(ops["TIMER"], "ActiveState,InvocationID") == {
        "ActiveState": "active", "InvocationID": ops["TIMER_IID"]}
    if int(timer.split()[1]) / 1e6 - time.monotonic() <= RUNTIME + 120:
        raise WaitForWindow
    protected = (
        ops["CADENCE"], "gent-foundation-dashboard.service", PRIOR_INTAKE_UNIT,
        "qa-foundation-296-128311552-direct-workerless-held-v1.service",
        "qa-foundation-296-128301969-final-tail-bootstrap-inspect-v1.service",
        "qa-foundation-296-128301969-direct-private-verification-v1.service",
    )
    for unit in protected:
        state = props(unit, "ActiveState,Job,MainPID,ControlGroup")
        if state["Job"] or state["MainPID"] != "0" or state["ControlGroup"] or state["ActiveState"] not in ("inactive", "failed"):
            raise WaitForWindow
    # Reserve the already admitted final-tail input until custody releases its transfer claim.
    if not (PRIOR_INTAKE / "custody.json").is_file():
        raise WaitForWindow


def admit():
    source, identity, wire, overlap, receiver = exact_inputs()
    require_window()
    predecessor = ref(PRIOR_INTAKE / "custody.json")
    secured = bound(predecessor)
    assert secured["bootstrap_slot"] == 128301969 and secured["input"]["generation"] == "1649156952202007"
    assert secured["copy_drained"] and secured["whole_file_sha256_verified_by_restore"]
    release_ref = ref(RELEASE)
    release = bound(release_ref)
    assert ref(release["roster"]["path"]) == release["roster"]
    assert ref(release["binding"]["path"]) == release["binding"]
    assert bound(release["qualification"])["same_cutoff_equivalent"]
    command = props(ops["CADENCE"], "ExecStart")["ExecStart"]
    assert release["binding"]["path"] + " run" in command
    path = BASE / f"horizon262-foundation-roster-227-98209556-successor-intake-{time.time_ns()}"
    check = subprocess.run([release["roster"]["path"], str(path), "--active-census"],
        check=False, capture_output=True, text=True, timeout=75)
    if check.returncode and "cadence lock is busy" in check.stderr:
        raise WaitForWindow
    if check.returncode:
        raise RuntimeError(check.stderr)
    census = json.loads(check.stdout)
    assert census == ref(path / "roster.json")
    roster = bound(census)
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise WaitForWindow from None
        require_window()
        assert props(ops["CADENCE"], "ExecStart")["ExecStart"] == command
        assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
        assert not roster["admission_issued"] and not roster["publication_authorized"]
        cap = roster["capacity"]
        assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
        owners = {name: props(name) for name in roster["owners"]}
        assert all(actual == {key: roster["owners"][name]["systemd"][key] for key in actual}
                   for name, actual in owners.items())
        guards = {}
        for guard in roster["periodic_guards"].values():
            assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"]}
            guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
        live = {line.split()[0] for line in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--no-legend", "--plain", "--no-pager").splitlines()
            if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                "jetstreamer-", "gent-foundation"))}
        support = ops["supplemental"](live - WATCHERS.keys(), owners, guards)
        for unit in live.intersection(WATCHERS) - owners.keys():
            link = ref(WATCHERS[unit])
            record = bound(link)
            actor = props(unit)
            assert record["unit"] == unit and not record["publication_authorized"]
            assert record["registration"] == ref(WATCHERS[unit].parent / "cadence-registration.json")
            assert actor["ActiveState"] == "active" and actor["ControlGroup"] == f"/system.slice/{unit}"
            assert all(actor[key] == value for key, value in record["watcher"].items())
            support[unit] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": link}
        physical = {36, 37, 100, 101}
        assert all(cpus(actor["AllowedCPUs"]).isdisjoint(physical)
                   for actor in (*owners.values(), *guards.values(), *(entry["owner"] for entry in support.values())))
        for cpu in (36, 37):
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                affinity = os.sched_getaffinity(int(task.name))
                assert len(affinity) == os.cpu_count() or affinity.isdisjoint(physical) or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        fs = os.statvfs(OUTPUT.parent)
        assert STATE.stat().st_dev == OUTPUT.parent.stat().st_dev == roster["filesystem_device"]
        floor = cap["required_disk_bytes"] + sum(entry["disk_bytes"] for entry in support.values()) + EVIDENCE
        ram = RAM + sum(int(entry["owner"]["MemoryMax"]) for entry in support.values())
        body = identity["size"]
        margins = {
            "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize)
                - floor - body - CONCURRENT_GROWTH_RESERVE,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - ram,
            "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - ram,
        }
        fit = seal(path / "single-copy-fit.json", {
            "census": census, "source": source, "support": support, "margins": margins,
            "protected_296_intake_custody": predecessor, "bootstrap_bytes": body,
            "evidence_bytes": EVIDENCE, "concurrent_growth_reserve_bytes": CONCURRENT_GROWTH_RESERVE,
            "minimum_free_bytes": floor, "transfer_ram_bytes": RAM, "admission_issued": False,
            "publication_authorized": False,
        })
        print(json.dumps({"fit": fit, "margins": margins}), flush=True)
        if min(margins.values()) < 0:
            raise WaitForWindow
        require_window()
        assert props(UNIT, "LoadState,ActiveState,Job") == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        OUTPUT.mkdir(mode=0o700)
        os.chown(OUTPUT, 1000, 1000)
        destination = OUTPUT / Path(identity["name"]).name
        receipt = OUTPUT / "gcs-restore.json"
        booking = seal(STATE / "admission.json", {
            "schema": "foundation-epoch227-98209556-bootstrap-intake-admission-v1", "source": source,
            "identity": identity, "receiver": receiver, "wire": wire, "predecessor_strict_overlap": overlap,
            "fit": fit, "destination": str(destination), "receipt": str(receipt), "maximum_elapsed_seconds": RUNTIME,
            "replay_admitted": False, "publication_authorized": False,
        })
        access = bound(ref(ACCESS))
        settings = (
            "AllowedCPUs=36-37", "CPUAffinity=36-37", "MemoryMax=4G", "MemorySwapMax=0", "TasksMax=128",
            f"RuntimeMaxSec={RUNTIME}", f"LimitFSIZE={body}", "User=ubuntu", "Group=ubuntu",
            "ProtectSystem=strict", "ProtectHome=read-only", "NoNewPrivileges=yes", "UMask=0077",
            f"ReadWritePaths={OUTPUT} /home/ubuntu/.config/gcloud", "OOMPolicy=kill", "Restart=no",
            f"StandardOutput=append:{STATE}/intake.log", f"StandardError=append:{STATE}/intake.log",
        )
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + UNIT,
            *("--property=" + setting for setting in settings),
            "--setenv=CLOUDSDK_CORE_DISABLE_PROMPTS=1", "--setenv=CLOUDSDK_CORE_DISABLE_FILE_LOGGING=1",
            "--setenv=CLOUDSDK_CONFIG=/home/ubuntu/.config/gcloud",
            "--setenv=CLOUDSDK_STORAGE_PROCESS_COUNT=1", "--setenv=CLOUDSDK_STORAGE_THREAD_COUNT=4",
            "--", "/usr/bin/python3", "-IB", str(RECEIVER), "--gcloud-bin", GCLOUD,
            "--gcloud-account", access["account"], "--billing-project", access["billing_project"],
            "--versioned-uri", identity["storage_url"], "--destination", str(destination),
            "--expected-size", str(body), "--expected-crc32c", identity["crc32c_hash"],
            "--expected-md5", identity["md5_hash"], "--receipt", str(receipt), "--filesystem", "/",
            "--minimum-free-bytes", str(floor), timeout=20)
        owner = props(UNIT)
        assert owner["Id"] == UNIT and owner["ActiveState"] == "active"
        assert owner["AllowedCPUs"] == "36-37" and owner["MemoryMax"] == str(RAM) and owner["MemorySwapMax"] == "0"
        launch = seal(STATE / "launch.json", {"admission": booking, "owner": owner})
        print(json.dumps({"launch": launch, "invocation": owner["InvocationID"]}), flush=True)
        return launch


def close_intake(launch):
    started = bound(launch)
    booking = bound(started["admission"])
    expected = booking["identity"]
    invocation = started["owner"]["InvocationID"]
    for _ in range(RUNTIME // 5 + 12):
        actor = props(UNIT, "ActiveState,InvocationID,Result,MainPID,ControlGroup")
        assert actor["ActiveState"] != "failed", actor
        if actor["ActiveState"] == "inactive":
            break
        assert actor["InvocationID"] == invocation
        time.sleep(5)
    _, cursor = closed(UNIT, invocation)
    snapshot, receipt = (Path(booking[key]) for key in ("destination", "receipt"))
    assert snapshot.parent == receipt.parent == OUTPUT
    assert receipt.stat().st_size < 65536
    report = json.loads(receipt.read_bytes())
    file, remote = report["file"], report["remote_object"]
    assert report["schema"] == "jetstreamer-bound-gcs-snapshot-restore-v1"
    assert report["source"] == "generation-pinned-download" and report["script_sha256"] == booking["receiver"]["sha256"]
    assert report["snapshot_slot"] == 98209556 and report["versioned_uri"] == expected["storage_url"]
    assert report["destination"] == str(snapshot) and report["generation"] == int(expected["generation"])
    assert report["remote_mutations"] is report["r2_mutations"] is False
    assert (remote["bucket"], remote["name"], remote["generation"], remote["versioned_uri"]) == (
        expected["bucket"], expected["name"], int(expected["generation"]), expected["storage_url"])
    assert file["size"] == remote["size"] == expected["size"]
    assert file["crc32c_base64"] == remote["crc32c_base64"] == expected["crc32c_hash"]
    assert file["md5_base64"] == remote["md5_base64"] == expected["md5_hash"]
    assert len(file["sha256"]) == 64 and set(file["sha256"]) <= set("0123456789abcdef")
    for path in (snapshot, receipt):
        assert path.resolve(strict=True) == path
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as handle:
            stamp = os.fstat(handle.fileno())
            assert stat.S_ISREG(stamp.st_mode) and stamp.st_uid == 1000 and stamp.st_nlink == 1
            assert stat.S_IMODE(stamp.st_mode) == 0o600
            if path == snapshot:
                assert (stamp.st_dev, stamp.st_ino, stamp.st_size, stamp.st_mtime_ns) == (
                    file["device"], file["inode"], file["size"], file["mtime_ns"])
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
    measured = snapshot.stat()
    assert (measured.st_dev, measured.st_ino, measured.st_size, measured.st_mtime_ns) == (
        file["device"], file["inode"], file["size"], file["mtime_ns"])
    result = seal(STATE / "custody.json", {
        "schema": "foundation-epoch227-98209556-successor-bootstrap-custody-v1",
        "bootstrap_slot": 98209556, "invocation_id": invocation, "pid1_success_cursor": cursor,
        "source": booking["source"], "predecessor_strict_overlap": booking["predecessor_strict_overlap"],
        "launch": launch, "admission": started["admission"], "receiver_receipt": ref(receipt),
        "input": {"path": str(snapshot), "sha256": file["sha256"], "bytes": measured.st_size,
            "generation": expected["generation"], "crc32c": expected["crc32c_hash"], "md5": expected["md5_hash"],
            "device": measured.st_dev, "inode": measured.st_ino, "mtime_ns": measured.st_mtime_ns,
            "ctime_ns": measured.st_ctime_ns},
        "copy_drained": True, "whole_file_sha256_verified_by_restore": True,
        "replay_admitted": False, "publication_authorized": False,
    })
    print(json.dumps(result), flush=True)


if sys.argv[1:] == ["static"]:
    source, identity, wire, overlap, receiver = exact_inputs()
    print(json.dumps({"source": source, "wire": wire, "overlap": overlap, "receiver": receiver,
                      "bootstrap_bytes": identity["size"], "publication_authorized": False}))
elif sys.argv[1:] == ["await"]:
    exact_inputs()
    if (STATE / "custody.json").is_file():
        print(json.dumps(ref(STATE / "custody.json")))
    else:
        with (STATE / "launch.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if (STATE / "launch.json").is_file():
                launch = ref(STATE / "launch.json")
            else:
                assert not (STATE / "admission.json").exists() and not OUTPUT.exists()
                deadline = time.monotonic() + 7 * 3600
                while time.monotonic() < deadline:
                    try:
                        launch = admit()
                        break
                    except WaitForWindow:
                        assert not (STATE / "admission.json").exists()
                        time.sleep(45)
                else:
                    raise SystemExit("No measured Foundation fit for epoch 227 bootstrap")
            close_intake(launch)
else:
    raise SystemExit("expected static or await")
